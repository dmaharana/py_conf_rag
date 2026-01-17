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
