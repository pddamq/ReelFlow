"""End-to-end API, FFmpeg, AI, Live Clipping, Publishing, and MCP verification tests."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health_and_dashboard(client):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    dash = await client.get("/api/v1/dashboard/overview")
    assert dash.status_code == 200
    data = dash.json()
    assert "stats" in data
    assert "engines" in data
    assert data["engines"]["ffmpeg"] is True


@pytest.mark.asyncio
async def test_full_studio_lifecycle(client):
    # 1. Generate real playable demo video via FFmpeg
    demo_resp = await client.post(
        "/api/v1/media/demo",
        json={"title": "抖音AI工作流爆款拆解测试", "duration": 8},
    )
    assert demo_resp.status_code == 200, demo_resp.text
    media = demo_resp.json()
    media_id = media["id"]
    assert media["duration"] >= 7.0
    assert media["video_url"] == f"/api/v1/media/{media_id}/stream"
    assert media["thumbnail_url"] == f"/api/v1/media/{media_id}/thumbnail"

    # Stream video & thumbnail
    stream_resp = await client.get(media["video_url"])
    assert stream_resp.status_code == 200
    assert len(stream_resp.content) > 5000

    thumb_resp = await client.get(media["thumbnail_url"])
    assert thumb_resp.status_code == 200
    assert len(thumb_resp.content) > 500

    # 2. Transcribe audio & export SRT / VTT
    tr_resp = await client.post("/api/v1/ai/transcribe", json={"media_id": media_id, "language": "zh"})
    assert tr_resp.status_code == 200, tr_resp.text
    tr = tr_resp.json()
    assert len(tr["segments"]) >= 3
    assert "-->" in tr["srt_text"]

    srt_resp = await client.get(f"/api/v1/ai/transcript/{tr['id']}/export/srt")
    assert srt_resp.status_code == 200
    assert "00:00:00,000" in srt_resp.text

    # 3. AI Viral Deconstruction & Script Rewriting
    ai_resp = await client.post(
        "/api/v1/ai/analyze",
        json={"media_id": media_id, "target_niche": "AI工具", "tone": "干货犀利"},
    )
    assert ai_resp.status_code == 200, ai_resp.text
    analysis = ai_resp.json()
    assert 50 <= analysis["viral_score"] <= 100
    assert len(analysis["rewrites"]) == 3
    assert len(analysis["titles"]) >= 3

    # 4. Live room & FFmpeg 9:16 Vertical Highlight Clip
    room_resp = await client.post(
        "/api/v1/live/rooms",
        json={
            "platform": "douyin",
            "room_url": "https://live.douyin.com/reelflow-demo",
            "streamer_name": "科技演示直播间",
        },
    )
    assert room_resp.status_code == 200
    room_id = room_resp.json()["id"]

    rec_resp = await client.post(
        f"/api/v1/live/rooms/{room_id}/record",
        json={"duration_seconds": 6, "simulate_if_offline": True},
    )
    assert rec_resp.status_code == 200
    rec_media_id = rec_resp.json()["media_id"]

    clips_resp = await client.post(
        "/api/v1/live/clips/auto-detect",
        json={
            "media_id": rec_media_id,
            "live_room_id": room_id,
            "clip_count": 1,
            "clip_duration": 3.0,
            "vertical": True,
        },
    )
    assert clips_resp.status_code == 200, clips_resp.text
    clips = clips_resp.json()
    assert len(clips) == 1
    clip_stream = await client.get(clips[0]["video_url"])
    assert clip_stream.status_code == 200
    assert len(clip_stream.content) > 2000

    # 5. QR login pairing + Publish task execution
    qr_start = await client.post(
        "/api/v1/publish/accounts/qr/start",
        json={"platform": "douyin", "account_name": "测试创作者号"},
    )
    assert qr_start.status_code == 200
    assert qr_start.json()["qr_image"].startswith("data:image/png;base64,")

    qr_confirm = await client.post(
        "/api/v1/publish/accounts/qr/confirm",
        json={"session_id": qr_start.json()["session_id"], "cookie_raw": "sessionid=demo_cookie"},
    )
    assert qr_confirm.status_code == 200
    acc_id = qr_confirm.json()["id"]

    pub_resp = await client.post(
        "/api/v1/publish/tasks",
        json={
            "media_id": media_id,
            "clip_id": clips[0]["id"],
            "account_id": acc_id,
            "platform": "douyin",
            "title": analysis["titles"][0],
            "tags": analysis["hashtags"][:3],
            "publish_now": True,
        },
    )
    assert pub_resp.status_code == 200
    assert pub_resp.json()["status"] == "published"

    # 6. MCP Hub interactive tool invocation
    mcp_info = await client.get("/api/v1/mcp/info")
    assert mcp_info.status_code == 200
    assert len(mcp_info.json()["tools"]) == 11

    mcp_call = await client.post(
        "/api/v1/mcp/invoke",
        json={"tool_name": "reelflow_list_media", "arguments": {"limit": 10}},
    )
    assert mcp_call.status_code == 200
    assert mcp_call.json()["result"]["count"] >= 2


@pytest.mark.asyncio
async def test_settings_update_and_masking(client):
    upd = await client.put(
        "/api/v1/settings",
        json={
            "values": {
                "llm_provider": "deepseek",
                "llm_api_key": "sk-test-secret-12345678",
                "llm_model": "deepseek-chat",
            }
        },
    )
    assert upd.status_code == 200
    vals = upd.json()["values"]
    assert vals["llm_api_key_configured"] is True
    assert "****" in vals["llm_api_key"]


def test_mcp_server_instantiation():
    from app.mcp.server import create_fastmcp_server

    server = create_fastmcp_server()
    assert server is not None


@pytest.mark.asyncio
async def test_bugfix_account_health_and_qr_one_time_ticket(client):
    """Regression: SQLite naive datetime check, QR account_name override, and one-time QR ticket."""
    qr = await client.post(
        "/api/v1/publish/accounts/qr/start",
        json={"platform": "douyin", "account_name": "初始名称"},
    )
    assert qr.status_code == 200
    sid = qr.json()["session_id"]

    # Confirm with updated account_name
    confirm = await client.post(
        "/api/v1/publish/accounts/qr/confirm",
        json={"session_id": sid, "cookie_raw": "sid=abc", "account_name": "修改后的科技主号"},
    )
    assert confirm.status_code == 200
    acc = confirm.json()
    assert acc["account_name"] == "修改后的科技主号"

    # Replaying the same QR session_id must fail (one-time ticket)
    replay = await client.post(
        "/api/v1/publish/accounts/qr/confirm",
        json={"session_id": sid, "cookie_raw": "sid=abc"},
    )
    assert replay.status_code == 404

    # Health check must succeed without naive vs aware datetime TypeError
    check = await client.post(f"/api/v1/publish/accounts/{acc['id']}/check")
    assert check.status_code == 200, check.text
    assert check.json()["status"] == "connected"


@pytest.mark.asyncio
async def test_bugfix_short_secret_masking_preserves_key(client):
    """Regression: 10-char secret must mask with '****' so subsequent saves do not overwrite real key."""
    from app.config import get_effective_setting

    r1 = await client.put("/api/v1/settings", json={"values": {"llm_api_key": "1234567890"}})
    assert r1.status_code == 200
    masked = r1.json()["values"]["llm_api_key"]
    assert masked == "1234****7890"

    # Re-submit masked value alongside another setting change
    r2 = await client.put(
        "/api/v1/settings",
        json={"values": {"llm_api_key": masked, "llm_model": "deepseek-reasoner"}},
    )
    assert r2.status_code == 200
    assert get_effective_setting("llm_api_key") == "1234567890"
    assert get_effective_setting("llm_model") == "deepseek-reasoner"


@pytest.mark.asyncio
async def test_bugfix_delete_media_cascades_records_and_files(client):
    """Regression: deleting media cascades transcripts, analyses, clips, and removes clip files on disk."""
    from pathlib import Path

    demo = await client.post("/api/v1/media/demo", json={"title": "级联删除验证", "duration": 6})
    media_id = demo.json()["id"]

    await client.post("/api/v1/ai/transcribe", json={"media_id": media_id})
    await client.post("/api/v1/ai/analyze", json={"media_id": media_id})
    clip_resp = await client.post(
        "/api/v1/live/clips",
        json={"media_id": media_id, "title": "测试切片", "start_sec": 0, "end_sec": 3, "vertical": True},
    )
    assert clip_resp.status_code == 200
    clip_file = Path(clip_resp.json()["file_path"])
    assert clip_file.exists()

    # Delete parent media
    del_resp = await client.delete(f"/api/v1/media/{media_id}")
    assert del_resp.status_code == 200
    assert not clip_file.exists()

    # Related records must be cascade-deleted
    assert (await client.get(f"/api/v1/ai/transcripts/{media_id}")).json() == []
    assert (await client.get(f"/api/v1/ai/analyses/{media_id}")).json() == []
    assert (await client.get(f"/api/v1/live/clips?media_id={media_id}")).json() == []


@pytest.mark.asyncio
async def test_bugfix_validation_and_external_parser_fallback(client):
    """Regression: reject non-http URLs, reject invalid clip ranges, and fallback when external parser is down."""
    bad_url = await client.post("/api/v1/media/parse", json={"url": "file:///etc/passwd"})
    assert bad_url.status_code == 400

    bad_clip = await client.post(
        "/api/v1/live/clips",
        json={"media_id": "med_none", "title": "bad", "start_sec": 8, "end_sec": 3},
    )
    assert bad_clip.status_code == 422

    # Point parser_api_url to an unreachable local port; parser should gracefully degrade instead of 500
    await client.put("/api/v1/settings", json={"values": {"parser_api_url": "http://127.0.0.1:19999", "parser_timeout": 2}})
    parsed = await client.post(
        "/api/v1/media/parse",
        json={"url": "https://v.douyin.com/fallback-test/", "download": False},
    )
    assert parsed.status_code == 200, parsed.text
    assert parsed.json()["status"] == "metadata_only"


@pytest.mark.asyncio
async def test_bugfix_mcp_2x_list_and_call_tool(client):
    """Regression: verify mcp 2.x MCPServer list_tools, list_resources, and call_tool end-to-end."""
    from app.mcp.server import create_fastmcp_server

    server = create_fastmcp_server()
    tools = await server.list_tools()
    resources = await server.list_resources()
    assert len(tools) == 11
    assert len(resources) == 2
    res = await server.call_tool("reelflow_system_status", {})
    assert res is not None


