"""Official Douyin Open Platform API v2 compliant client.

Reference: https://developer.open-douyin.com
Supports:
- OAuth 2.0 authorization URL generation
- Access token exchange & refresh
- User profile query
- Video upload & creation (publish)
- Authorized video list & comment management
- Webhook SHA-1 signature verification
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from app.config import get_effective_setting


DOUYIN_OPEN_BASE = "https://open.douyin.com"


class DouyinOpenAPIClient:
    """Compliant HTTP client for the official Douyin Open Platform."""

    def __init__(
        self,
        client_key: str | None = None,
        client_secret: str | None = None,
        redirect_uri: str | None = None,
        timeout: int = 30,
    ) -> None:
        self.client_key = (client_key if client_key is not None else str(get_effective_setting("douyin_client_key") or "")).strip()
        self.client_secret = (
            client_secret if client_secret is not None else str(get_effective_setting("douyin_client_secret") or "")
        ).strip()
        self.redirect_uri = (
            redirect_uri if redirect_uri is not None else str(get_effective_setting("douyin_redirect_uri") or "")
        ).strip()
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.client_key and self.client_secret)

    def build_oauth_url(
        self,
        scopes: str = "user_info,video.create.bind,video.list.bind,video.data.bind",
        state: str = "reelflow_oauth",
        redirect_uri: str | None = None,
    ) -> str:
        """Build official Douyin OAuth 2.0 consent page URL."""
        params = {
            "client_key": self.client_key or "YOUR_DOUYIN_CLIENT_KEY",
            "response_type": "code",
            "scope": scopes,
            "redirect_uri": redirect_uri or self.redirect_uri,
            "state": state,
        }
        return f"{DOUYIN_OPEN_BASE}/platform/oauth/connect/?{urlencode(params)}"

    @staticmethod
    def verify_webhook_signature(client_secret: str, raw_body: bytes, signature: str) -> bool:
        """Verify X-Douyin-Signature (SHA-1 of client_secret + raw HTTP body)."""
        expected = hashlib.sha1(client_secret.encode("utf-8") + raw_body).hexdigest()
        return expected.lower() == signature.strip().lower()

    async def exchange_code_for_token(self, code: str) -> dict[str, Any]:
        """Exchange OAuth authorization code for access_token & open_id."""
        if not self.is_configured:
            raise ValueError("DOUYIN_CLIENT_KEY and DOUYIN_CLIENT_SECRET must be configured first.")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{DOUYIN_OPEN_BASE}/oauth/access_token/",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={
                    "client_key": self.client_key,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def refresh_access_token(self, refresh_token: str) -> dict[str, Any]:
        """Refresh an existing Douyin OAuth access_token."""
        if not self.is_configured:
            raise ValueError("DOUYIN_CLIENT_KEY and DOUYIN_CLIENT_SECRET must be configured first.")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{DOUYIN_OPEN_BASE}/oauth/refresh_token/",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={
                    "client_key": self.client_key,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def get_user_info(self, access_token: str, open_id: str) -> dict[str, Any]:
        """Fetch authorized Douyin account nickname & avatar."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{DOUYIN_OPEN_BASE}/oauth/userinfo/",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={"access_token": access_token, "open_id": open_id},
            )
            resp.raise_for_status()
            return resp.json()

    async def upload_video(self, access_token: str, open_id: str, video_path: Path) -> dict[str, Any]:
        """Upload a local video file to Douyin Open Platform to obtain video_id."""
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        async with httpx.AsyncClient(timeout=max(120, self.timeout)) as client:
            with video_path.open("rb") as fh:
                resp = await client.post(
                    f"{DOUYIN_OPEN_BASE}/api/douyin/v1/video/upload_video/",
                    params={"open_id": open_id},
                    headers={"access-token": access_token},
                    files={"video": (video_path.name, fh, "video/mp4")},
                )
                resp.raise_for_status()
                return resp.json()

    async def create_video(
        self,
        access_token: str,
        open_id: str,
        video_id: str,
        *,
        text: str,
        poi_id: str | None = None,
        micro_app_id: str | None = None,
    ) -> dict[str, Any]:
        """Publish an uploaded video_id to the authorized Douyin account."""
        payload: dict[str, Any] = {
            "video_id": video_id,
            "text": text,
        }
        if poi_id:
            payload["poi_id"] = poi_id
        if micro_app_id:
            payload["micro_app_id"] = micro_app_id

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{DOUYIN_OPEN_BASE}/api/douyin/v1/video/create_video/",
                params={"open_id": open_id},
                headers={
                    "access-token": access_token,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()

    async def list_videos(self, access_token: str, open_id: str, cursor: int = 0, count: int = 10) -> dict[str, Any]:
        """List published videos for the authorized account."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(
                f"{DOUYIN_OPEN_BASE}/api/douyin/v1/video/video_list/",
                params={"open_id": open_id, "cursor": cursor, "count": count},
                headers={"access-token": access_token},
            )
            resp.raise_for_status()
            return resp.json()

    async def list_comments(
        self,
        access_token: str,
        open_id: str,
        item_id: str,
        cursor: int = 0,
        count: int = 20,
    ) -> dict[str, Any]:
        """List comments on an authorized video (requires item.comment scope)."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(
                f"{DOUYIN_OPEN_BASE}/api/douyin/v1/item/comment/",
                params={"open_id": open_id, "item_id": item_id, "cursor": cursor, "count": count},
                headers={"access-token": access_token},
            )
            resp.raise_for_status()
            return resp.json()
