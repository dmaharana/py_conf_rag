from typing import Dict, Optional
from pydantic import BaseModel
from app.config.settings import settings

class ConfluenceInstanceConfig(BaseModel):
    url: str
    type: str
    is_public: bool = False
    auth_type: Optional[str] = None
    email: Optional[str] = None
    api_token: Optional[str] = None
    pat: Optional[str] = None
    oauth_client_id: Optional[str] = None
    oauth_client_secret: Optional[str] = None
    oauth_redirect_uri: Optional[str] = None

def load_confluence_instances() -> Dict[str, ConfluenceInstanceConfig]:
    instances = {}
    for instance_name in settings.CONFLUENCE_INSTANCES:
        instance_name_upper = instance_name.upper()
        instances[instance_name] = ConfluenceInstanceConfig(
            url=getattr(settings, f"CONFLUENCE_{instance_name_upper}_URL"),
            type=getattr(settings, f"CONFLUENCE_{instance_name_upper}_TYPE"),
            is_public=getattr(settings, f"CONFLUENCE_{instance_name_upper}_IS_PUBLIC", False),
            auth_type=getattr(settings, f"CONFLUENCE_{instance_name_upper}_AUTH_TYPE", None),
            email=getattr(settings, f"CONFLUENCE_{instance_name_upper}_EMAIL", None),
            api_token=getattr(settings, f"CONFLUENCE_{instance_name_upper}_API_TOKEN", None),
            pat=getattr(settings, f"CONFLUENCE_{instance_name_upper}_PAT", None),
            oauth_client_id=getattr(settings, f"CONFLUENCE_{instance_name_upper}_OAUTH_CLIENT_ID", None),
            oauth_client_secret=getattr(settings, f"CONFLUENCE_{instance_name_upper}_OAUTH_CLIENT_SECRET", None),
            oauth_redirect_uri=getattr(settings, f"CONFLUENCE_{instance_name_upper}_OAUTH_REDIRECT_URI", None),
        )
    return instances
