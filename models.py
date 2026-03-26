from sqlalchemy import Column, Integer, String, Float, Boolean
from sqlalchemy.orm import declarative_base
from pydantic import BaseModel
from typing import Optional

Base = declarative_base()

# SQLAlchemy Models (Database)

class APIKeyDB(Base):
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    request_limit = Column(Integer, default=0) # 0 means unlimited
    requests_used = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

class StatsDB(Base):
    __tablename__ = "app_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    total_downloads = Column(Integer, default=0)
    total_requests = Column(Integer, default=0)
    total_bandwidth_mb = Column(Float, default=0.0)

# Pydantic Models (API requests/responses)

class DownloadRequest(BaseModel):
    url: str
    api_key: Optional[str] = None

class CreateAPIKeyRequest(BaseModel):
    name: str
    request_limit: int = 0
    admin_password: str

class APIKeyResponse(BaseModel):
    key: str
    name: str
    request_limit: int
    requests_used: int
    is_active: bool

class StatsResponse(BaseModel):
    total_downloads: int
    total_requests: int
    total_bandwidth_mb: float

class AdminRequest(BaseModel):
    admin_password: str
