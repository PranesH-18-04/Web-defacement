from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

# User schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: str = "VIEWER"  # ADMIN, ENGINEER, VIEWER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# Asset schemas
class AssetCreate(BaseModel):
    url: str
    name: str
    scan_interval: int = Field(default=60, ge=5)  # in minutes, minimum 5 mins

class AssetUpdate(BaseModel):
    url: Optional[str] = None
    name: Optional[str] = None
    scan_interval: Optional[int] = Field(None, ge=5)
    status: Optional[str] = None

class AssetResponse(BaseModel):
    id: int
    user_id: int
    url: str
    name: str
    scan_interval: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

# Snapshot schemas
class SnapshotResponse(BaseModel):
    id: int
    asset_id: int
    image_url: str
    dom_hash: str
    generated_at: datetime

    class Config:
        from_attributes = True

# VulnerabilityScan schemas
class VulnerabilityScanResponse(BaseModel):
    id: int
    asset_id: int
    raw_results: Dict[str, Any]
    severity_score: float
    created_at: datetime

    class Config:
        from_attributes = True

# AuditLog schemas
class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    action: str
    ip_address: Optional[str] = None
    timestamp: datetime
    metadata_json: Optional[Dict[str, Any]] = None
    chain_hash: str

    class Config:
        from_attributes = True

# Manual Scan Request response
class ScanTriggerResponse(BaseModel):
    message: str
    task_id: str
