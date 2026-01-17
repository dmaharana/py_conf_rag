from typing import Dict, Optional
from atlassian import Confluence
from app.config.confluence import load_confluence_instances, ConfluenceInstanceConfig
from app.db.models import ConfluenceToken
from app.core.encryption import decrypt_token

class MultiInstanceConfluenceClient:
    def __init__(self):
        self.instances = load_confluence_instances()

    def get_client_for_user(
        self,
        instance_name: str,
        user_token: Optional[ConfluenceToken] = None,
        use_public_creds: bool = False
    ) -> Confluence:
        """Get Confluence client for specific instance and user"""

        config = self.instances.get(instance_name)
        if not config:
            raise ValueError(f"Instance {instance_name} not configured")

        # Priority: User SSO token > Public credentials
        if user_token and not use_public_creds:
            if user_token.token_type == "oauth2":
                access_token = decrypt_token(user_token.access_token)
                return Confluence(
                    url=config.url,
                    token=access_token
                )
            elif user_token.token_type == "pat":
                pat = decrypt_token(user_token.access_token)
                return Confluence(
                    url=config.url,
                    token=pat
                )

        # Use public/instance-level credentials
        if config.is_public:
            if config.auth_type == "basic":
                return Confluence(
                    url=config.url,
                    username=config.email,
                    password=config.api_token
                )
            elif config.auth_type == "personal_access_token":
                pat = config.pat
                return Confluence(
                    url=config.url,
                    token=pat
                )

        raise ValueError(f"No valid credentials for instance {instance_name}")
