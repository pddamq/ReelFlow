"""Unit tests for the Official Douyin Open Platform API v2 adapter."""

from __future__ import annotations

import hashlib

from app.engines.douyin_openapi import DouyinOpenAPIClient


def test_douyin_oauth_url_generation():
    client = DouyinOpenAPIClient(
        client_key="aw_demo_key",
        client_secret="aw_demo_secret",
        redirect_uri="http://127.0.0.1:8000/api/v1/publish/douyin/oauth/callback",
    )
    assert client.is_configured is True
    url = client.build_oauth_url(scopes="user_info,video.create.bind", state="xyz123")
    assert url.startswith("https://open.douyin.com/platform/oauth/connect/?")
    assert "client_key=aw_demo_key" in url
    assert "state=xyz123" in url
    assert "video.create.bind" in url


def test_douyin_webhook_sha1_verification():
    secret = "test_client_secret"
    body = b'{"event":"verify_webhook","content":{"challenge":123456}}'
    valid_sig = hashlib.sha1(secret.encode("utf-8") + body).hexdigest()

    assert DouyinOpenAPIClient.verify_webhook_signature(secret, body, valid_sig) is True
    assert DouyinOpenAPIClient.verify_webhook_signature(secret, body, "deadbeef") is False
