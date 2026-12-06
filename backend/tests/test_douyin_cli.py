"""Unit and API tests for the Official Douyin Open CLI (`douyin-open-cli`) adapter."""

from __future__ import annotations

import pytest

from app.engines.douyin_cli import _parse_json_envelope


def test_parse_json_envelope_clean_and_multiline():
    assert _parse_json_envelope('{"code":0,"data":{"ok":true}}') == {"code": 0, "data": {"ok": True}}
    noisy = "Checking update...\n{\"status\":\"pending\",\"retry_after_seconds\":3}"
    assert _parse_json_envelope(noisy) == {"status": "pending", "retry_after_seconds": 3}
    assert _parse_json_envelope("plain text output") == {"raw_output": "plain text output"}


@pytest.mark.asyncio
async def test_douyin_cli_endpoints_graceful_when_not_installed(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.engines.douyin_cli.resolve_douyin_cli_binary", lambda: None)

    st = await client.get("/api/v1/douyin-cli/status")
    assert st.status_code == 200
    body = st.json()
    assert body["installed"] is False
    assert body["safe_mode"] is True
    assert "install.ps1" in body["install"]["windows_powershell"]

    # Write guardrail: even if confirm=False, dry_run stays True
    rep = await client.post(
        "/api/v1/douyin-cli/comments/reply",
        json={"item_id": "12345", "content": "hello", "dry_run": False, "confirm": False},
    )
    assert rep.status_code == 200
    assert rep.json()["dry_run"] is True
    assert rep.json()["installed"] is False

    # Publishing via douyin_cli channel gracefully completes dry-run when CLI is absent
    pub = await client.post(
        "/api/v1/publish/tasks",
        json={
            "platform": "douyin",
            "channel_mode": "douyin_cli",
            "title": "CLI 通道验证",
            "tags": ["#douyin-open-cli"],
            "publish_now": True,
        },
    )
    assert pub.status_code == 200
    assert pub.json()["channel_mode"] == "douyin_cli"
    assert "douyin-open-cli" in pub.json()["result_log"]
