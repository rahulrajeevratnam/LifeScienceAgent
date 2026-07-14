import logging
import os
import time

import httpx

logger = logging.getLogger(__name__)

_token_cache: dict = {"access_token": None, "expires_at": 0.0}


def _fetch_token(token_url: str, cid: str, cred: str) -> dict:
    resp = httpx.post(
        token_url,
        data={"grant_type": "client_credentials"},
        auth=(cid, cred),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def get_icsm_token() -> str:
    """Get a valid ICSM access token using client credentials OAuth2 flow.

    Returns a cached token if still valid (with 60s buffer), otherwise fetches new.
    All credentials are read from environment variables only.

    Required env vars:
      ICSM_TOKEN_URL     - OAuth2 token endpoint
      ICSM_CLIENT_ID     - OAuth2 client ID
      ICSM_CLIENT_SECRET - OAuth2 client secret (API key)
    """
    if _token_cache["access_token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["access_token"]

    turl = os.environ.get("ICSM_TOKEN_URL")
    cid = os.environ.get("ICSM_CLIENT_ID")
    cred_env = os.environ.get("ICSM_CLIENT_SECRET")

    if not all([turl, cid, cred_env]):
        missing = [k for k, v in {
            "ICSM_TOKEN_URL": turl,
            "ICSM_CLIENT_ID": cid,
            "ICSM_CLIENT_SECRET": cred_env
        }.items() if not v]
        raise EnvironmentError(f"Missing required env vars: {missing}")

    token_data = _fetch_token(turl, cid, cred_env)

    _token_cache["access_token"] = token_data["access_token"]
    _token_cache["expires_at"] = time.time() + token_data.get("expires_in", 3600)
    logger.info("ICSM token fetched successfully, expires_in=%s", token_data.get("expires_in"))
    return _token_cache["access_token"]


def get_icsm_base_url() -> str:
    """Get the ICSM API base URL from environment."""
    url = os.environ.get("ICSM_BASE_URL", "")
    if not url:
        raise EnvironmentError("ICSM_BASE_URL environment variable not set")
    return url.rstrip("/")
