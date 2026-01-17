# Confluence RAG Application - Complete Implementation Plan

## Overview

This document provides a comprehensive implementation plan for building a RAG (Retrieval-Augmented Generation) application that searches Confluence spaces from multiple instances and provides AI-powered responses.

### Key Features

- ✅ Multi-instance Confluence support (Cloud + Data Center)
- ✅ Multiple authentication methods (Basic Auth, PAT, OAuth2 SSO)
- ✅ User preferences with allowlist/blocklist for instances/spaces
- ✅ Per-user and per-instance rate limiting with 429 handling
- ✅ LLM cost tracking with configurable limits
- ✅ Admin dashboard for configuration management
- ✅ Role-based access control (Admin/User)
- ✅ Kubernetes deployment ready

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    React Frontend                         │
│  - User login (JWT)                                       │
│  - SSO login (OAuth2)                                    │
│  - Instance/Space selection (allowlist/blocklist)            │
│  - Chat UI with streaming                                   │
│  - Cost visibility (user/admin)                              │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                   FastAPI Backend                          │
│  ├─ Authentication Layer                                   │
│  │  ├─ JWT auth (app login)                            │
│  │  ├─ OAuth2 flow (Confluence SSO)                     │
│  │  └─ PAT support                                       │
│  ├─ Confluence Service                                     │
│  │  ├─ Multi-instance client                               │
│  │  ├─ CQL search (with user tokens or app creds)        │
│  │  └─ Content retrieval                                 │
│  ├─ User Preferences                                      │
│  │  ├─ Allowlist (include instances/spaces)               │
│  │  └─ Blocklist (exclude instances/spaces)               │
│  ├─ Rate Limiting                                        │
│  │  ├─ Per-instance (default spaces)                     │
│  │  ├─ Per-user (SSO authenticated)                     │
│  │  └─ 429 handling with backoff                        │
│  ├─ Cost Tracking                                        │
│  │  ├─ Per-user costs in Redis                            │
│  │  └─ Configurable limits in .env                        │
│  └─ Admin Endpoints                                      │
│     ├─ Manage LLM settings                                 │
│     ├─ Manage Confluence instances                          │
│     ├─ User management                                    │
│     └─ Cost reports (all users)                            │
└──────────────┬──────────────────────┬─────────────────────┘
               │                      │
               ▼                      ▼
┌────────────────────┐    ┌──────────────────┐
│  PostgreSQL       │    │     Redis        │
│  ├─ Users        │    │  ├─ Costs        │
│  ├─ SSO Tokens   │    │  ├─ Rate limits  │
│  ├─ Preferences  │    │  └─ Cache        │
│  └─ Config      │    └──────────────────┘
└────────────────────┘
               │
               ▼
┌────────────────────┐    ┌──────────────────┐
│ Confluence       │    │  LLM Service    │
│  ├─ Cloud       │    │  (OpenAI-      │
│  ├─ Data Center │    │   compatible)    │
│  └─ Multiple   │    └──────────────────┘
│     instances   │
└────────────────────┘
```

---

## Technology Stack

### Backend (Python)

| Component | Technology | Rationale |
|-----------|-----------|------------|
| Framework | FastAPI | Async, auto-docs, WebSocket support |
| Confluence API | atlassian-python-api | Python library for Confluence |
| Database | PostgreSQL + SQLAlchemy | Robust, scalable |
| Cache | Redis | Rate limiting, cost tracking |
| LLM | OpenAI SDK | Compatible with any OpenAI-style API |
| Authentication | JWT + OAuth2 | Standard, secure |
| Encryption | cryptography (Fernet) | Secure token storage |
| Rate Limiting | Redis + Token Bucket | Distributed, efficient |

### Frontend (React/TypeScript)

| Component | Technology | Rationale |
|-----------|-----------|------------|
| Framework | Next.js 14/15 | RSC, Server Actions |
| UI Library | shadcn/ui | Modern, customizable |
| State Management | Zustand | Lightweight, simple |
| Streaming | Server Actions | Built-in Next.js support |
| Markdown | react-markdown | Content rendering |
| Forms | React Hook Form | Type-safe forms |

---

## Phase 1: Foundation & Configuration (Week 1)

### 1.1 Environment Configuration

Create `.env.example` file:

```bash
# === Application Settings ===
APP_NAME=Confluence RAG
APP_ENV=production
DEBUG=false
SECRET_KEY=your-secret-key-change-in-production
JWT_SECRET_KEY=your-jwt-secret-change-in-production
JWT_EXPIRATION_HOURS=24

# === Database ===
DATABASE_URL=postgresql://user:password@postgres:5432/confluence_rag
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=40

# === Redis ===
REDIS_URL=redis://redis:6379/0
REDIS_MAX_CONNECTIONS=50

# === Confluence Instances (comma-separated names) ===
CONFLUENCE_INSTANCES=cloud1,dc1,cloud2

# === Confluence Instance: cloud1 (Cloud) ===
CONFLUENCE_CLOUD1_URL=https://your-company.atlassian.net/wiki
CONFLUENCE_CLOUD1_TYPE=cloud
CONFLUENCE_CLOUD1_IS_PUBLIC=true
CONFLUENCE_CLOUD1_AUTH_TYPE=basic
CONFLUENCE_CLOUD1_EMAIL=user@company.com
CONFLUENCE_CLOUD1_API_TOKEN=your_api_token
# OAuth2 for SSO
CONFLUENCE_CLOUD1_OAUTH_CLIENT_ID=your_oauth_client_id
CONFLUENCE_CLOUD1_OAUTH_CLIENT_SECRET=your_oauth_client_secret
CONFLUENCE_CLOUD1_OAUTH_REDIRECT_URI=https://your-app.com/api/auth/confluence/callback

# === Confluence Instance: dc1 (Data Center) ===
CONFLUENCE_DCTEST_URL=https://confluence.company.com
CONFLUENCE_DCTEST_TYPE=datacenter
CONFLUENCE_DCTEST_IS_PUBLIC=true
CONFLUENCE_DCTEST_AUTH_TYPE=personal_access_token
CONFLUENCE_DCTEST_PAT=your_pat_token
# OAuth2 for SSO
CONFLUENCE_DCTEST_OAUTH_CLIENT_ID=your_oauth_client_id
CONFLUENCE_DCTEST_OAUTH_CLIENT_SECRET=your_oauth_client_secret
CONFLUENCE_DCTEST_OAUTH_REDIRECT_URI=https://your-app.com/api/auth/confluence/callback

# === Default Search Spaces (for non-SSO users) ===
DEFAULT_SEARCH_INSTANCES=cloud1
DEFAULT_SEARCH_SPACES=space1,space2,space3

# === LLM Configuration ===
LLM_API_BASE_URL=http://llm-service:8000/v1
LLM_API_KEY=your_llm_api_key
LLM_MODEL=your-model-name
LLM_MAX_TOKENS=4096
LLM_TEMPERATURE=0.7
LLM_TIMEOUT=120

# === Cost Tracking ===
LLM_COST_LIMIT_DAILY=50.0
LLM_COST_LIMIT_MONTHLY=500.0
LLM_COST_PER_1K_INPUT_TOKENS=0.00015
LLM_COST_PER_1K_OUTPUT_TOKENS=0.0006

# === Rate Limiting ===
RATE_LIMIT_DEFAULT_INSTANCES_REQUESTS_PER_MINUTE=20
RATE_LIMIT_DEFAULT_INSTANCES_TOKENS_PER_MINUTE=10000
RATE_LIMIT_USER_REQUESTS_PER_MINUTE=60
RATE_LIMIT_USER_TOKENS_PER_MINUTE=30000
RATE_LIMIT_MAX_RETRY_ATTEMPTS=5
RATE_LIMIT_RETRY_DELAY_MS=1000
RATE_LIMIT_EXPONENTIAL_BACKOFF_BASE=2

# === Encryption (for SSO tokens) ===
ENCRYPTION_KEY=your-32-byte-encryption-key-use-keymanager
ENCRYPTION_ALGORITHM=AES-GCM

# === Admin Settings ===
DEFAULT_ADMIN_EMAIL=admin@company.com
DEFAULT_ADMIN_PASSWORD=change-in-production

# === CORS ===
ALLOWED_ORIGINS=https://your-frontend.com
```

### 1.2 Project Structure

```
backend/
├── app/
│   ├── main.py                          # FastAPI entrypoint
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py                  # Pydantic settings
│   │   ├── confluence.py               # Confluence instances config
│   │   └── encryption.py               # Encryption utilities
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── auth.py                  # Authentication (JWT, OAuth2)
│   │       ├── chat.py                  # Chat/RAG endpoints
│   │       ├── users.py                 # User management
│   │       ├── admin.py                 # Admin endpoints
│   │       ├── confluence.py            # Confluence SSO
│   │       ├── preferences.py           # User preferences
│   │       └── health.py               # Health checks
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py                # JWT/auth, password hashing
│   │   ├── deps.py                   # Dependencies
│   │   └── encryption.py              # Token encryption
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                    # SQLAlchemy base
│   │   ├── session.py                 # Database session
│   │   └── models.py                 # SQLAlchemy models
│   ├── confluence/
│   │   ├── __init__.py
│   │   ├── client.py                  # Multi-instance client
│   │   ├── auth.py                    # Authentication handlers
│   │   ├── search.py                  # CQL search
│   │   ├── content.py                 # Content retrieval
│   │   └── oauth2.py                 # OAuth2 flow
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py                  # LLM client (OpenAI-compatible)
│   │   ├── cost_tracker.py            # Cost monitoring
│   │   └── rate_limiter.py            # Rate limiting
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py            # Authentication logic
│   │   ├── user_service.py            # User management
│   │   ├── admin_service.py           # Admin operations
│   │   ├── preference_service.py       # User preferences
│   │   └── confluence_service.py      # Confluence operations
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py                   # Auth schemas
│   │   ├── user.py                   # User schemas
│   │   ├── admin.py                  # Admin schemas
│   │   ├── chat.py                   # Chat schemas
│   │   ├── confluence.py              # Confluence schemas
│   │   └── preferences.py            # Preference schemas
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── rate_limit.py              # Rate limit utilities
│   │   ├── retry.py                  # Retry logic with backoff
│   │   └── logger.py                 # Logging configuration
│   └── exceptions/
│       ├── __init__.py
│       └── custom.py                 # Custom exceptions
├── tests/
├── migrations/                       # Alembic migrations
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

### 1.3 Database Models

```python
# backend/db/models.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)  # Nullable for SSO-only users
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))

    # Relationships
    confluence_tokens = relationship("ConfluenceToken", back_populates="user", cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")

class ConfluenceToken(Base):
    __tablename__ = "confluence_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    instance_name = Column(String(100), nullable=False, index=True)
    access_token = Column(Text, nullable=False)  # Encrypted
    refresh_token = Column(Text, nullable=True)  # Encrypted
    token_type = Column(String(50), nullable=False)  # "oauth2" or "pat"
    scopes = Column(String(500), nullable=True)  # OAuth scopes used
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="confluence_tokens")

class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)

    # Allowlist (instances/spaces to INCLUDE)
    allowed_instances = Column(JSON, nullable=True, default=list)  # ["cloud1", "dc1"]
    allowed_spaces = Column(JSON, nullable=True, default=dict)  # {"cloud1": ["space1", "space2"]}

    # Blocklist (instances/spaces to EXCLUDE)
    blocked_instances = Column(JSON, nullable=True, default=list)  # ["dc1"]
    blocked_spaces = Column(JSON, nullable=True, default=dict)  # {"cloud1": ["space3"]}

    # Other preferences
    max_results = Column(Integer, default=10, nullable=False)
    default_search_scope = Column(String(50), default="all", nullable=False)  # "all", "allowed_only", "blocked_only"

    # Relationships
    user = relationship("User", back_populates="preferences")

class ConfigLog(Base):
    __tablename__ = "config_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    config_type = Column(String(50), nullable=False)  # "llm", "confluence", "rate_limit"
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
```

---

## Phase 2: Authentication System (Week 1-2)

### 2.1 JWT Authentication

```python
# backend/core/security.py
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm="HS256")
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        return None
```

### 2.2 Token Encryption

```python
# backend/core/encryption.py
from cryptography.fernet import Fernet
from app.config.settings import settings
import base64

def get_encryption_key() -> bytes:
    """Convert 32-byte key to Fernet-compatible key"""
    key_bytes = settings.ENCRYPTION_KEY.encode()
    return base64.urlsafe_b64encode(key_bytes[:32])[:44]

cipher = Fernet(get_encryption_key())

def encrypt_token(token: str) -> str:
    """Encrypt sensitive token data"""
    if not token:
        return None
    encrypted = cipher.encrypt(token.encode())
    return encrypted.decode()

def decrypt_token(encrypted_token: str) -> Optional[str]:
    """Decrypt sensitive token data"""
    if not encrypted_token:
        return None
    try:
        decrypted = cipher.decrypt(encrypted_token.encode())
        return decrypted.decode()
    except Exception:
        return None
```

### 2.3 OAuth2 Flow for Confluence

```python
# backend/confluence/oauth2.py
from typing import Optional, Dict, Any
import requests
from app.config.confluence import load_confluence_instances
from app.core.encryption import encrypt_token

class ConfluenceOAuth2Handler:
    @staticmethod
    def get_authorization_url(instance_name: str, state: str) -> str:
        """Generate OAuth2 authorization URL"""
        config = load_confluence_instances().get(instance_name)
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
        return f"{auth_url}?{'&'.join([f'{k}={v}' for k, v in params.items()])}"

    @staticmethod
    async def exchange_code_for_tokens(
        instance_name: str,
        code: str
    ) -> Dict[str, Any]:
        """Exchange authorization code for access and refresh tokens"""
        config = load_confluence_instances().get(instance_name)

        token_url = "https://auth.atlassian.com/oauth/token"
        data = {
            "grant_type": "authorization_code",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "code": code,
            "redirect_uri": config.oauth_redirect_uri
        }

        response = requests.post(token_url, data=data)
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
        config = load_confluence_instances().get(instance_name)

        token_url = "https://auth.atlassian.com/oauth/token"
        data = {
            "grant_type": "refresh_token",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "refresh_token": refresh_token
        }

        response = requests.post(token_url, data=data)
        response.raise_for_status()

        return response.json()
```

---

## Phase 3: Confluence Integration with Multi-Instance Support (Week 2)

### 3.1 Multi-Instance Client

```python
# backend/confluence/client.py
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
```

### 3.2 CQL Search with Instance Preferences

```python
# backend/confluence/search.py
from typing import List, Dict, Any, Optional
import asyncio
from app.confluence.client import MultiInstanceConfluenceClient
from app.db.models import UserPreference
from app.utils.retry import retry_with_backoff

class ConfluenceSearchService:
    def __init__(self):
        self.client_manager = MultiInstanceConfluenceClient()

    @retry_with_backoff(max_retries=5, base_delay=1000)
    async def search_with_preferences(
        self,
        query: str,
        user_id: Optional[int] = None,
        user_preferences: Optional[UserPreference] = None,
        user_tokens: Optional[Dict[str, Any]] = None,
        max_results_per_instance: int = 10
    ) -> List[Dict[str, Any]]:
        """Search Confluence based on user preferences"""

        # Determine which instances to search
        instances_to_search = await self._get_instances_to_search(
            user_id=user_id,
            user_preferences=user_preferences
        )

        # Get clients for each instance
        clients = {}
        for instance_name in instances_to_search:
            user_token = user_tokens.get(instance_name) if user_tokens else None
            try:
                clients[instance_name] = self.client_manager.get_client_for_user(
                    instance_name=instance_name,
                    user_token=user_token
                )
            except Exception as e:
                print(f"Error getting client for {instance_name}: {e}")

        # Search in parallel
        tasks = []
        for instance_name, client in clients.items():
            spaces = await self._get_spaces_to_search(
                instance_name=instance_name,
                user_preferences=user_preferences
            )

            task = self._search_single_instance(
                client=client,
                instance_name=instance_name,
                query=query,
                space_keys=spaces,
                max_results=max_results_per_instance,
                user_id=user_id  # For per-user rate limiting
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten and filter errors
        all_results = []
        for result in results:
            if isinstance(result, Exception):
                print(f"Search error: {result}")
                continue
            all_results.extend(result)

        return all_results

    async def _get_instances_to_search(
        self,
        user_id: Optional[int],
        user_preferences: Optional[UserPreference]
    ) -> List[str]:
        """Determine which instances to search based on preferences"""

        if not user_preferences:
            # No preferences - use default instances
            from app.config.settings import settings
            return settings.DEFAULT_SEARCH_INSTANCES

        # Apply allowlist/blocklist
        from app.config.settings import settings

        all_instances = list(settings.CONFLUENCE_INSTANCES.keys())

        # Apply allowlist (if not empty)
        if user_preferences.allowed_instances:
            all_instances = [
                inst for inst in all_instances
                if inst in user_preferences.allowed_instances
            ]

        # Apply blocklist
        if user_preferences.blocked_instances:
            all_instances = [
                inst for inst in all_instances
                if inst not in user_preferences.blocked_instances
            ]

        return all_instances

    async def _get_spaces_to_search(
        self,
        instance_name: str,
        user_preferences: Optional[UserPreference]
    ) -> Optional[List[str]]:
        """Determine which spaces to search for an instance"""

        if not user_preferences:
            return None  # Search all spaces

        # Check instance-specific preferences
        instance_spaces = user_preferences.allowed_spaces.get(instance_name)
        instance_blocked = user_preferences.blocked_spaces.get(instance_name)

        if instance_spaces and not instance_spaces.empty():
            return instance_spaces

        if instance_blocked and not instance_blocked.empty():
            return None  # Block all spaces for this instance

        return None  # Search all spaces

    async def _search_single_instance(
        self,
        client: Confluence,
        instance_name: str,
        query: str,
        space_keys: Optional[List[str]],
        max_results: int,
        user_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Search a single Confluence instance with CQL"""

        from app.utils.rate_limit import check_rate_limit
        from app.config.confluence import load_confluence_instances

        config = load_confluence_instances()[instance_name]

        # Check rate limit
        # If user_id exists: per-user rate limiting
        # If no user_id: per-instance rate limiting (default spaces)
        await check_rate_limit(
            instance_name=instance_name,
            user_id=user_id,
            action="search"
        )

        # Build CQL query
        cql = f'text ~ "{query}"'
        if space_keys:
            space_cql = " OR ".join([f'space = "{sk}"' for sk in space_keys])
            cql = f'({cql}) AND ({space_cql})'

        try:
            # Execute search
            results = client.cql(
                cql=cql,
                limit=max_results,
                expand=["body.storage", "space"]
            )

            # Process results
            processed_results = []
            for result in results.get("results", []):
                content = result.get("content", {})
                processed_results.append({
                    "instance": instance_name,
                    "instance_url": config.url,
                    "page_id": content.get("id"),
                    "title": content.get("title"),
                    "space_key": content.get("space", {}).get("key"),
                    "space_name": content.get("space", {}).get("name"),
                    "excerpt": result.get("excerpt"),
                    "url": f"{config.url}/pages/viewpage.action?pageId={content.get('id')}",
                    "content": content.get("body", {}).get("storage", {}).get("value", "")[:10000]  # Limit content size
                })

            return processed_results

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                # Rate limited - let retry_with_backoff handle it
                raise e
            else:
                raise e
```

### 3.3 429 Rate Limit Handling

```python
# backend/utils/retry.py
import asyncio
import time
from typing import Callable, Any, Optional
from functools import wraps

def retry_with_backoff(
    max_retries: int = 5,
    base_delay: int = 1000,
    exponential_base: int = 2
):
    """Decorator for retrying with exponential backoff"""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            from app.config.settings import settings

            last_exception = None

            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    # Check if it's a 429 error
                    if hasattr(e, 'response') and e.response.status_code == 429:
                        if attempt < max_retries - 1:
                            delay = base_delay * (exponential_base ** attempt)
                            print(f"Rate limited (429), retrying in {delay}ms... (attempt {attempt + 1}/{max_retries})")
                            await asyncio.sleep(delay / 1000)
                            continue

                    # Re-raise non-429 errors or if max retries reached
                    raise e

            raise last_exception

        return wrapper
    return decorator
```

---

## Phase 4: Rate Limiting System (Week 2-3)

### 4.1 Rate Limiting Implementation

```python
# backend/llm/rate_limiter.py
import redis
import time
from typing import Optional
from app.config.settings import settings

class RedisRateLimiter:
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL)

    async def check_and_consume(
        self,
        instance_name: str,
        user_id: Optional[int],
        action: str = "search"
    ) -> bool:
        """
        Check and consume rate limit

        For default spaces: rate limit per instance
        For SSO users: rate limit per user
        """

        current_time = time.time()

        if user_id:
            # Per-user rate limiting (SSO authenticated)
            key = f"rate_limit:user:{user_id}:{action}"
            limit_requests = settings.RATE_LIMIT_USER_REQUESTS_PER_MINUTE
            limit_tokens = settings.RATE_LIMIT_USER_TOKENS_PER_MINUTE
        else:
            # Per-instance rate limiting (default spaces)
            key = f"rate_limit:instance:{instance_name}:{action}"
            limit_requests = settings.RATE_LIMIT_DEFAULT_INSTANCES_REQUESTS_PER_MINUTE
            limit_tokens = settings.RATE_LIMIT_DEFAULT_INSTANCES_TOKENS_PER_MINUTE

        minute_key = f"{key}:{int(current_time / 60)}"

        # Get current counts
        pipe = self.redis_client.pipeline()
        pipe.hget(minute_key, "requests")
        pipe.hget(minute_key, "tokens")
        requests, tokens = pipe.execute()

        request_count = int(requests or 0)
        token_count = int(tokens or 0)

        # Check limits
        if request_count >= limit_requests:
            return False, f"Request rate limit exceeded for {key}"

        if token_count >= limit_tokens:
            return False, f"Token rate limit exceeded for {key}"

        # Increment counters
        self.redis_client.hincrby(minute_key, "requests", 1)
        self.redis_client.expire(minute_key, 120)  # 2 minutes TTL

        return True, None

async def check_rate_limit(
    instance_name: str,
    user_id: Optional[int],
    action: str = "search"
):
    """Helper function to check rate limit"""
    limiter = RedisRateLimiter()
    allowed, message = await limiter.check_and_consume(
        instance_name=instance_name,
        user_id=user_id,
        action=action
    )

    if not allowed:
        from app.exceptions.custom import RateLimitExceeded
        raise RateLimitExceeded(detail=message)
```

---

## Phase 5: LLM Integration with Cost Control (Week 3)

### 5.1 LLM Client

```python
# backend/llm/client.py
from openai import AsyncOpenAI
from app.config.settings import settings

class LLMClient:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_API_BASE_URL,
            timeout=settings.LLM_TIMEOUT
        )
        self.model = settings.LLM_MODEL

    async def generate_response(
        self,
        query: str,
        context: str,
        stream: bool = True,
        max_tokens: int = None
    ):
        """Generate response with retrieved context"""

        system_prompt = """You are a helpful assistant that answers questions based on Confluence documentation.
Use ONLY the provided context to answer. If the answer is not in the context, say so clearly.
Cite your sources by mentioning the page title and Confluence instance.
Provide clear, accurate, and concise answers."""

        user_prompt = f"""Context from Confluence:
{context}

Question: {query}

Please provide a clear answer based on the context above. If information is not sufficient, say so."""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=max_tokens or settings.LLM_MAX_TOKENS,
            temperature=settings.LLM_TEMPERATURE,
            stream=stream
        )

        return response
```

### 5.2 Cost Tracker

```python
# backend/llm/cost_tracker.py
import redis
import json
from datetime import datetime, date
from typing import Dict, Optional
from app.config.settings import settings

class CostTracker:
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL)
        self.daily_limit = settings.LLM_COST_LIMIT_DAILY
        self.monthly_limit = settings.LLM_COST_LIMIT_MONTHLY

    async def track_usage(
        self,
        user_id: int,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """Track token usage and calculate cost"""

        # Calculate cost
        input_cost = (input_tokens / 1000) * settings.LLM_COST_PER_1K_INPUT_TOKENS
        output_cost = (output_tokens / 1000) * settings.LLM_COST_PER_1K_OUTPUT_TOKENS
        total_cost = input_cost + output_cost

        # Store in Redis
        today = date.today().isoformat()
        month_key = f"cost:{date.today().strftime('%Y-%m')}"
        daily_key = f"cost:{today}"
        user_daily_key = f"user_cost:{user_id}:{today}"

        # Increment counters
        pipe = self.redis_client.pipeline()

        # Global costs
        pipe.hincrbyfloat(month_key, "total", total_cost)
        pipe.hincrbyfloat(month_key, "input_tokens", input_tokens)
        pipe.hincrbyfloat(month_key, "output_tokens", output_tokens)

        pipe.hincrbyfloat(daily_key, "total", total_cost)

        # Per-user costs
        pipe.hincrbyfloat(user_daily_key, "total", total_cost)
        pipe.hincrbyfloat(user_daily_key, "input_tokens", input_tokens)
        pipe.hincrbyfloat(user_daily_key, "output_tokens", output_tokens)

        # Set expiration
        pipe.expire(daily_key, 604800)  # 7 days
        pipe.expire(user_daily_key, 604800)
        pipe.expire(month_key, 7776000)  # 90 days

        await pipe.execute()

        return total_cost

    async def check_limits(self, user_id: int) -> Dict[str, Any]:
        """Check if within cost limits"""

        today = date.today().isoformat()
        month_key = f"cost:{date.today().strftime('%Y-%m')}"
        daily_key = f"cost:{today}"
        user_daily_key = f"user_cost:{user_id}:{today}"

        # Get costs
        pipe = self.redis_client.pipeline()
        pipe.hget(daily_key, "total")
        pipe.hget(month_key, "total")
        pipe.hget(user_daily_key, "total")
        global_daily, global_monthly, user_daily = pipe.execute()

        return {
            "user_daily_cost": float(user_daily or 0),
            "global_daily_cost": float(global_daily or 0),
            "global_monthly_cost": float(global_monthly or 0),
            "daily_limit": self.daily_limit,
            "monthly_limit": self.monthly_limit,
            "user_daily_remaining": max(0, self.daily_limit - float(user_daily or 0)),
            "within_daily_limit": float(user_daily or 0) < self.daily_limit,
            "within_monthly_limit": float(global_monthly or 0) < self.monthly_limit
        }

    async def get_user_costs(
        self,
        user_id: int,
        days: int = 7
    ) -> Dict[str, Any]:
        """Get cost usage report for specific user"""

        from datetime import timedelta

        report = {"days": [], "total_cost": 0, "total_tokens": 0}

        for i in range(days):
            day = (date.today() - timedelta(days=i)).isoformat()
            key = f"user_cost:{user_id}:{day}"

            day_data = self.redis_client.hgetall(key)
            if day_data:
                day_cost = float(day_data.get(b"total", 0))
                day_tokens = int(day_data.get(b"input_tokens", 0)) + int(day_data.get(b"output_tokens", 0))

                report["days"].append({
                    "date": day,
                    "cost": day_cost,
                    "tokens": day_tokens
                })
                report["total_cost"] += day_cost
                report["total_tokens"] += day_tokens

        return report

    async def get_all_users_costs(
        self,
        days: int = 7
    ) -> Dict[str, Dict[str, Any]]:
        """Get cost usage for all users (admin only)"""

        from datetime import timedelta

        all_user_costs = {}

        for i in range(days):
            day = (date.today() - timedelta(days=i)).isoformat()
            pattern = f"user_cost:*:{day}"

            keys = self.redis_client.keys(pattern)

            for key in keys:
                # Extract user_id from key
                user_id_str = key.decode().split(":")[1]
                user_id = int(user_id_str)

                day_data = self.redis_client.hgetall(key)
                if day_data:
                    day_cost = float(day_data.get(b"total", 0))

                    if user_id not in all_user_costs:
                        all_user_costs[user_id] = {
                            "total_cost": 0,
                            "total_tokens": 0,
                            "days": []
                        }

                    all_user_costs[user_id]["total_cost"] += day_cost
                    all_user_costs[user_id]["days"].append({
                        "date": day,
                        "cost": day_cost
                    })

        return all_user_costs
```

---

## Phase 6: User Preferences System (Week 2-3)

### 6.1 Preference Management

```python
# backend/services/preference_service.py
from typing import List, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import UserPreference, User
from app.schemas.preferences import (
    UserPreferenceCreate,
    UserPreferenceUpdate,
    UserPreferenceResponse
)

class PreferenceService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_preferences(
        self,
        user_id: int
    ) -> Optional[UserPreference]:
        """Get user preferences"""
        result = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def create_or_update_preferences(
        self,
        user_id: int,
        preferences: UserPreferenceCreate
    ) -> UserPreference:
        """Create or update user preferences"""
        existing = await self.get_user_preferences(user_id)

        if existing:
            # Update existing
            existing.allowed_instances = preferences.allowed_instances
            existing.allowed_spaces = preferences.allowed_spaces
            existing.blocked_instances = preferences.blocked_instances
            existing.blocked_spaces = preferences.blocked_spaces
            existing.max_results = preferences.max_results
            existing.default_search_scope = preferences.default_search_scope
            await self.db.commit()
            await self.db.refresh(existing)
            return existing
        else:
            # Create new
            new_pref = UserPreference(
                user_id=user_id,
                allowed_instances=preferences.allowed_instances or [],
                allowed_spaces=preferences.allowed_spaces or {},
                blocked_instances=preferences.blocked_instances or [],
                blocked_spaces=preferences.blocked_spaces or {},
                max_results=preferences.max_results or 10,
                default_search_scope=preferences.default_search_scope or "all"
            )
            self.db.add(new_pref)
            await self.db.commit()
            await self.db.refresh(new_pref)
            return new_pref
```

---

## Phase 7: Chat API with Streaming (Week 3-4)

### 7.1 Main Chat Endpoint

```python
# backend/api/routes/chat.py
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.confluence.search import ConfluenceSearchService
from app.confluence.content import ConfluenceContentService
from app.llm.client import LLMClient
from app.llm.cost_tracker import CostTracker
from app.core.deps import get_db, get_current_user
from app.schemas.chat import ChatRequest
from app.services.preference_service import PreferenceService
from app.services.confluence_service import ConfluenceService
import json

router = APIRouter()

@router.post("/")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Main RAG chat endpoint with streaming"""

    # 1. Check cost limits
    cost_tracker = CostTracker()
    limits = await cost_tracker.check_limits(current_user["id"])

    if not limits["within_daily_limit"]:
        raise HTTPException(
            status_code=429,
            detail=f"Daily cost limit reached: ${limits['user_daily_cost']:.2f}/${limits['daily_limit']}"
        )

    # 2. Get user preferences
    preference_service = PreferenceService(db)
    user_preferences = await preference_service.get_user_preferences(current_user["id"])

    # 3. Get user's Confluence tokens
    confluence_service = ConfluenceService(db)
    user_tokens = await confluence_service.get_user_tokens(current_user["id"])

    # 4. Search Confluence with preferences
    search_service = ConfluenceSearchService()

    max_results = user_preferences.max_results if user_preferences else 10

    try:
        search_results = await search_service.search_with_preferences(
            query=chat_request.query,
            user_id=current_user["id"],
            user_preferences=user_preferences,
            user_tokens=user_tokens,
            max_results_per_instance=max_results
        )
    except Exception as e:
        # Log error but continue with empty results
        print(f"Search error: {e}")
        search_results = []

    if not search_results:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in Confluence"
        )

    # 5. Retrieve full content for results
    content_service = ConfluenceContentService()
    pages_to_fetch = [
        {"instance": r["instance"], "page_id": r["page_id"]}
        for r in search_results
    ]
    page_contents = await content_service.get_multiple_pages(pages_to_fetch)

    # 6. Build context
    context_parts = []
    sources = []

    for result, content in zip(search_results, page_contents):
        if isinstance(content, Exception):
            continue

        # Truncate content if too large
        content_text = content["content"][:5000]

        context_parts.append(f"""
From {result['instance']} - Space: {result['space_name']}
Title: {result['title']}
URL: {result['url']}

{content_text}
---
""")

        sources.append({
            "title": result["title"],
            "url": result["url"],
            "space": result["space_name"],
            "instance": result["instance"],
            "instance_url": result["instance_url"]
        })

    context = "\n\n".join(context_parts)

    # 7. Generate streaming response
    llm_client = LLMClient()

    async def stream_response():
        input_tokens = len(context.split())  # Rough estimate
        output_tokens = 0

        # Track before streaming
        await cost_tracker.track_usage(
            user_id=current_user["id"],
            model=llm_client.model,
            input_tokens=input_tokens,
            output_tokens=0
        )

        try:
            response = await llm_client.generate_response(
                query=chat_request.query,
                context=context,
                stream=True
            )

            async def generator():
                nonlocal output_tokens
                async for chunk in response:
                    if chunk.choices[0].delta.content:
                        content = chunk.choices[0].delta.content
                        output_tokens += len(content.split())
                        yield f"data: {json.dumps({'content': content})}\n\n"

                # Track final cost
                await cost_tracker.track_usage(
                    user_id=current_user["id"],
                    model=llm_client.model,
                    input_tokens=0,
                    output_tokens=output_tokens
                )

                # Send sources at end
                yield f"data: {json.dumps({'type': 'sources', 'data': sources})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            return StreamingResponse(generator(), media_type="text/event-stream")

        except Exception as e:
            # Error occurred, send error message
            async def error_generator():
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            return StreamingResponse(error_generator(), media_type="text/event-stream")

    return await stream_response()
```

---

## Phase 8: Admin Endpoints (Week 4)

### 8.1 Admin Management

```python
# backend/api/routes/admin.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.deps import get_db, get_current_user, require_admin
from app.services.user_service import UserService
from app.services.confluence_service import ConfluenceService
from app.llm.cost_tracker import CostTracker
from app.schemas.admin import (
    UserListResponse,
    ConfigUpdate,
    CostReport
)
from app.db.models import User, ConfigLog
from app.config.settings import settings
from datetime import date

router = APIRouter()

@router.get("/users", response_model=list[UserListResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """List all users"""
    user_service = UserService(db)
    return await user_service.list_users(skip=skip, limit=limit)

@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role: str,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update user role"""
    if role not in ["admin", "user"]:
        raise HTTPException(status_code=400, detail="Invalid role")

    user_service = UserService(db)
    user = await user_service.update_user_role(user_id, role)

    # Log config change
    await log_config_change(
        admin_id=current_user["id"],
        config_type="user_role",
        old_value={"user_id": user_id, "old_role": user.role.value},
        new_value={"user_id": user_id, "new_role": role},
        db=db
    )

    return {"message": "User role updated successfully"}

@router.get("/costs/report")
async def get_cost_report(
    days: int = 7,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get cost report for all users"""
    cost_tracker = CostTracker()
    report = await cost_tracker.get_all_users_costs(days=days)

    # Add user details
    user_service = UserService(db)
    for user_id, data in report.items():
        user = await user_service.get_user_by_id(user_id)
        if user:
            data["email"] = user.email
            data["role"] = user.role.value

    return report

@router.get("/costs/user/{user_id}")
async def get_user_cost_report(
    user_id: int,
    days: int = 30,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get cost report for specific user"""
    cost_tracker = CostTracker()
    return await cost_tracker.get_user_costs(user_id, days)

@router.put("/config/llm")
async def update_llm_config(
    config: ConfigUpdate,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update LLM configuration (stored in ConfigLog, not .env)"""

    # Validate config
    valid_keys = [
        "LLM_API_BASE_URL",
        "LLM_MODEL",
        "LLM_MAX_TOKENS",
        "LLM_TEMPERATURE",
        "LLM_COST_LIMIT_DAILY",
        "LLM_COST_LIMIT_MONTHLY"
    ]

    for key in config.changes.keys():
        if key not in valid_keys:
            raise HTTPException(status_code=400, detail=f"Invalid config key: {key}")

    # Log config change
    await log_config_change(
        admin_id=current_user["id"],
        config_type="llm",
        old_value={},
        new_value=config.changes,
        db=db
    )

    return {"message": "LLM configuration updated"}

async def log_config_change(
    admin_id: int,
    config_type: str,
    old_value: dict,
    new_value: dict,
    db: AsyncSession
):
    """Log configuration changes"""
    log_entry = ConfigLog(
        admin_id=admin_id,
        config_type=config_type,
        old_value=old_value,
        new_value=new_value
    )
    db.add(log_entry)
    await db.commit()
```

---

## Phase 9: React Frontend (Week 4-5)

### 9.1 Chat Interface

```typescript
// frontend/src/components/chat/ChatInterface.tsx
'use client'

import { useState, useRef, useEffect } from 'react'
import { ChatMessage } from './ChatMessage'
import { ChatInput } from './ChatInput'
import { InstanceSelector } from '../settings/InstanceSelector'
import { useChat } from '@/hooks/useChat'
import { useCostMonitor } from '@/hooks/useCostMonitor'
import { usePreferences } from '@/hooks/usePreferences'

export function ChatInterface() {
  const { messages, sendMessage, isLoading } = useChat()
  const { costUsage, limits, refreshCosts } = useCostMonitor()
  const { preferences } = usePreferences()
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const [showInstanceSelector, setShowInstanceSelector] = useState(false)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSendMessage = async (message: string) => {
    await sendMessage(message)
    await refreshCosts()
  }

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <header className="bg-white border-b p-4">
        <div className="flex justify-between items-center">
          <h1 className="text-xl font-bold">Confluence AI Assistant</h1>
          <div className="flex items-center gap-4">
            {/* Cost Info */}
            <div className="text-sm text-gray-600">
              Daily Cost: ${costUsage.daily_cost.toFixed(2)} / ${limits.daily_limit}
            </div>
            {/* Instance Selector Button */}
            <button
              onClick={() => setShowInstanceSelector(true)}
              className="px-3 py-1 bg-blue-500 text-white rounded"
            >
              Select Instances/Spaces
            </button>
          </div>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}
        {isLoading && (
          <div className="flex items-center text-gray-500">
            <div className="animate-spin mr-2">🔄</div>
            Searching Confluence...
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t p-4">
        <ChatInput
          onSend={handleSendMessage}
          disabled={isLoading}
        />
      </div>

      {/* Instance Selector Modal */}
      {showInstanceSelector && (
        <InstanceSelector
          onClose={() => setShowInstanceSelector(false)}
          preferences={preferences}
        />
      )}
    </div>
  )
}
```

### 9.2 Instance/Space Selector (Allowlist/Blocklist)

```typescript
// frontend/src/components/settings/InstanceSelector.tsx
'use client'

import { useState } from 'react'
import { useInstances } from '@/hooks/useInstances'

interface InstanceSelectorProps {
  onClose: () => void
  preferences: UserPreferences
  onSave: (preferences: UserPreferences) => Promise<void>
}

export function InstanceSelector({ onClose, preferences, onSave }: InstanceSelectorProps) {
  const { instances } = useInstances()
  const [localPreferences, setLocalPreferences] = useState(preferences)

  const toggleInstanceAllowed = (instanceName: string) => {
    const allowed = localPreferences.allowed_instances || []
    const blocked = localPreferences.blocked_instances || []

    if (allowed.includes(instanceName)) {
      // Remove from allowlist
      setLocalPreferences({
        ...localPreferences,
        allowed_instances: allowed.filter(i => i !== instanceName)
      })
    } else if (blocked.includes(instanceName)) {
      // Remove from blocklist
      setLocalPreferences({
        ...localPreferences,
        blocked_instances: blocked.filter(i => i !== instanceName)
      })
    } else {
      // Add to allowlist
      setLocalPreferences({
        ...localPreferences,
        allowed_instances: [...allowed, instanceName]
      })
    }
  }

  const toggleInstanceBlocked = (instanceName: string) => {
    const allowed = localPreferences.allowed_instances || []
    const blocked = localPreferences.blocked_instances || []

    if (blocked.includes(instanceName)) {
      // Remove from blocklist
      setLocalPreferences({
        ...localPreferences,
        blocked_instances: blocked.filter(i => i !== instanceName)
      })
    } else if (allowed.includes(instanceName)) {
      // Remove from allowlist
      setLocalPreferences({
        ...localPreferences,
        allowed_instances: allowed.filter(i => i !== instanceName)
      })
    } else {
      // Add to blocklist
      setLocalPreferences({
        ...localPreferences,
        blocked_instances: [...blocked, instanceName]
      })
    }
  }

  const handleSave = async () => {
    await onSave(localPreferences)
    onClose()
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 max-w-4xl w-full max-h-[80vh] overflow-y-auto">
        <h2 className="text-xl font-bold mb-4">Select Instances and Spaces to Search</h2>

        <div className="flex gap-6">
          {/* Instances List */}
          <div className="flex-1">
            <h3 className="font-semibold mb-2">Confluence Instances</h3>

            {instances.map((instance) => {
              const isAllowed = localPreferences.allowed_instances?.includes(instance.name)
              const isBlocked = localPreferences.blocked_instances?.includes(instance.name)

              return (
                <div key={instance.name} className="flex items-center justify-between p-2 border-b">
                  <div>
                    <div className="font-medium">{instance.name}</div>
                    <div className="text-sm text-gray-600">{instance.url}</div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => toggleInstanceAllowed(instance.name)}
                      className={`px-3 py-1 rounded ${
                        isAllowed ? 'bg-green-500 text-white' : 'bg-gray-200'
                      }`}
                    >
                      {isAllowed ? '✓ Allowed' : 'Allow'}
                    </button>
                    <button
                      onClick={() => toggleInstanceBlocked(instance.name)}
                      className={`px-3 py-1 rounded ${
                        isBlocked ? 'bg-red-500 text-white' : 'bg-gray-200'
                      }`}
                    >
                      {isBlocked ? '✗ Blocked' : 'Block'}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-300 rounded"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="px-4 py-2 bg-blue-500 text-white rounded"
          >
            Save Preferences
          </button>
        </div>
      </div>
    </div>
  )
}
```

### 9.3 Admin Dashboard

```typescript
// frontend/src/components/admin/AdminDashboard.tsx
'use client'

import { useState } from 'react'
import { UserTable } from './UserTable'
import { CostReport } from './CostReport'
import { ConfigEditor } from './ConfigEditor'

type Tab = 'users' | 'costs' | 'config'

export function AdminDashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('users')

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">Admin Dashboard</h1>

      {/* Tabs */}
      <div className="flex gap-2 mb-6">
        <button
          onClick={() => setActiveTab('users')}
          className={`px-4 py-2 rounded ${
            activeTab === 'users' ? 'bg-blue-500 text-white' : 'bg-gray-200'
          }`}
        >
          Users
        </button>
        <button
          onClick={() => setActiveTab('costs')}
          className={`px-4 py-2 rounded ${
            activeTab === 'costs' ? 'bg-blue-500 text-white' : 'bg-gray-200'
          }`}
        >
          Costs
        </button>
        <button
          onClick={() => setActiveTab('config')}
          className={`px-4 py-2 rounded ${
            activeTab === 'config' ? 'bg-blue-500 text-white' : 'bg-gray-200'
          }`}
        >
          Configuration
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'users' && <UserTable />}
      {activeTab === 'costs' && <CostReport />}
      {activeTab === 'config' && <ConfigEditor />}
    </div>
  )
}
```

---

## Phase 10: Kubernetes Deployment (Week 6)

### 10.1 Backend Deployment

```yaml
# k8s/backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: confluence-rag-backend
  labels:
    app: confluence-rag-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: confluence-rag-backend
  template:
    metadata:
      labels:
        app: confluence-rag-backend
    spec:
      containers:
      - name: backend
        image: your-registry/confluence-rag-backend:latest
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: database-url
        - name: REDIS_URL
          value: "redis://redis-service:6379/0"
        - name: JWT_SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: jwt-secret
        - name: ENCRYPTION_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: encryption-key
        # Confluence instances
        - name: CONFLUENCE_INSTANCES
          valueFrom:
            configMapKeyRef:
              name: confluence-config
              key: instances
        - name: CONFLUENCE_CLOUD1_URL
          valueFrom:
            configMapKeyRef:
              name: confluence-config
              key: cloud1-url
        # ... more instance configs
        # LLM config
        - name: LLM_API_BASE_URL
          valueFrom:
            configMapKeyRef:
              name: llm-config
              key: api-base-url
        - name: LLM_API_KEY
          valueFrom:
            secretKeyRef:
              name: llm-secrets
              key: api-key
        # Rate limits
        - name: RATE_LIMIT_DEFAULT_INSTANCES_REQUESTS_PER_MINUTE
          valueFrom:
            configMapKeyRef:
              name: rate-limit-config
              key: default-requests-per-minute
        # Cost limits
        - name: LLM_COST_LIMIT_DAILY
          valueFrom:
            configMapKeyRef:
              name: cost-config
              key: daily-limit
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: confluence-rag-backend
spec:
  selector:
    app: confluence-rag-backend
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: confluence-rag-backend-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: confluence-rag-backend
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### 10.2 ConfigMaps and Secrets

```yaml
# k8s/confluence-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: confluence-config
data:
  instances: "cloud1,dc1,cloud2"
  # Cloud instance 1
  cloud1-url: "https://your-company.atlassian.net/wiki"
  cloud1-type: "cloud"
  cloud1-is-public: "true"
  cloud1-auth-type: "basic"
  cloud1-email: "user@company.com"
  # Data Center instance
  dctest-url: "https://confluence.company.com"
  dctest-type: "datacenter"
  dctest-is-public: "true"
  dctest-auth-type: "personal_access_token"
  # Default search spaces
  default-search-instances: "cloud1"
  default-search-spaces: "space1,space2,space3"
---
apiVersion: v1
kind: Secret
metadata:
  name: confluence-secrets
type: Opaque
stringData:
  cloud1-api-token: "your_api_token"
  cloud1-oauth-client-id: "your_oauth_client_id"
  cloud1-oauth-client-secret: "your_oauth_client_secret"
  dctest-pat: "your_pat_token"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: llm-config
data:
  api-base-url: "http://llm-service:8000/v1"
  model: "your-model-name"
  max-tokens: "4096"
  temperature: "0.7"
---
apiVersion: v1
kind: Secret
metadata:
  name: llm-secrets
type: Opaque
stringData:
  api-key: "your_llm_api_key"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: cost-config
data:
  daily-limit: "50.0"
  monthly-limit: "500.0"
  cost-per-1k-input-tokens: "0.00015"
  cost-per-1k-output-tokens: "0.0006"
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: rate-limit-config
data:
  default-instances-requests-per-minute: "20"
  default-instances-tokens-per-minute: "10000"
  user-requests-per-minute: "60"
  user-tokens-per-minute: "30000"
  max-retry-attempts: "5"
  retry-delay-ms: "1000"
---
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
type: Opaque
stringData:
  database-url: "postgresql://user:password@postgres-service:5432/confluence_rag"
  jwt-secret: "your-jwt-secret-key"
  encryption-key: "your-32-byte-encryption-key"
```

---

## Implementation Timeline

| Phase | Duration | Deliverables |
|--------|----------|--------------|
| 1. Foundation | 1 week | Config system, project structure, database models, encryption |
| 2. Authentication | 1 week | JWT auth, OAuth2 flow, token storage, SSO login |
| 3. Confluence Integration | 1 week | Multi-instance client, CQL search, preferences, rate limiting |
| 4. User Preferences | 1 week | Allowlist/blocklist, preference endpoints, React UI |
| 5. LLM & Cost Control | 1 week | LLM client, cost tracker, rate limiting |
| 6. Chat API | 1 week | Streaming chat, context building, error handling |
| 7. Admin Endpoints | 1 week | User management, cost reports, config management |
| 8. React Frontend | 1 week | Chat UI, instance selector, admin dashboard |
| 9. K8s Deployment | 1 week | Dockerfiles, manifests, HPA, monitoring |
| **Total** | **9 weeks** | **Production-ready system** |

---

## Summary of Key Features

✅ **Multi-Instance Confluence Support**
- Cloud and Data Center instances
- Multiple authentication methods (Basic, PAT, OAuth2)
- Configurable public/default instances

✅ **Authentication**
- JWT-based app authentication
- OAuth2 SSO integration with token refresh
- Personal Access Token support
- Encrypted token storage

✅ **User Preferences**
- Allowlist (include specific instances/spaces)
- Blocklist (exclude specific instances/spaces)
- Per-user persistent storage

✅ **Rate Limiting**
- Per-instance rate limiting for default spaces
- Per-user rate limiting for SSO-authenticated users
- 429 handling with exponential backoff
- Token bucket algorithm

✅ **Cost Tracking**
- Per-user cost monitoring
- Configurable daily/monthly limits
- Admin cost reports
- Real-time cost visibility

✅ **Admin Features**
- User management (create, update roles)
- LLM configuration management
- Confluence instance management
- Cost reports and analytics
- Configuration change audit log

✅ **Kubernetes Deployment**
- Scalable deployment with HPA
- ConfigMaps and Secrets for configuration
- Health checks and resource limits
- Redis for caching and rate limiting

---

## Next Steps

1. Review this implementation plan
2. Set up development environment with Docker Compose
3. Begin Phase 1: Foundation & Configuration
4. Create GitHub repository and set up CI/CD pipeline
5. Implement each phase according to timeline
6. Test thoroughly before deploying to production

---

**Document Version:** 1.0
**Last Updated:** 2025-01-17
**Status:** Ready for Implementation
