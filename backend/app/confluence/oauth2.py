from typing import Optional, Dict, Any
import httpx
from app.config.confluence import load_confluence_instances
from app.core.encryption import encrypt_token

class ConfluenceOAuth2Handler:
    @staticmethod
    def get_authorization_url(instance_name: str, state: str) -> str:
        """Generate OAuth2 authorization URL"""
        instances = load_confluence_instances()
        config = instances.get(instance_name)
        if not config or config.type != "cloud":
            raise ValueError(f"OAuth2 not supported for instance {instance_name}")

        params = {
            "client_id": config.oauth_client_id,
            "response_type": "code",
            "redirect_uri": config.oauth_redirect_uri,
            "scope": "read:confluence-content.all read:confluence-space.summary offline_access",
            "state": state
        }

        auth_url = "https://auth.atlassian.com/authorize"
        # The params need to be URL encoded
        from urllib.parse import urlencode
        return f"{auth_url}?{urlencode(params)}"

    @staticmethod
    async def exchange_code_for_tokens(
        instance_name: str,
        code: str
    ) -> Dict[str, Any]:
        """Exchange authorization code for access and refresh tokens"""
        instances = load_confluence_instances()
        config = instances.get(instance_name)

        token_url = "https://auth.atlassian.com/oauth/token"
        data = {
            "grant_type": "authorization_code",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "code": code,
            "redirect_uri": config.oauth_redirect_uri
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            response.raise_for_status()

        tokens = response.json()

        return {
            "access_token": tokens.get("access_token"),
            "refresh_token": tokens.get("refresh_token"),
            "expires_in": tokens.get("expires_in"),
            "scope": tokens.get("scope")
        }

    @staticmethod
    async def refresh_access_token(
        instance_name: str,
        refresh_token: str
    ) -> Dict[str, Any]:
        """Refresh access token using refresh token"""
        instances = load_confluence_instances()
        config = instances.get(instance_name)

        token_url = "https://auth.atlassian.com/oauth/token"
        data = {
            "grant_type": "refresh_token",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "refresh_token": refresh_token
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            response.raise_for_status()

        return response.json()
