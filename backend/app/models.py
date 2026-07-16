import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, JSON, Text
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="VIEWER", nullable=False)  # ADMIN, ENGINEER, VIEWER
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    assets = relationship("Asset", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user")

class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    url = Column(String, nullable=False)
    name = Column(String, nullable=False)
    scan_interval = Column(Integer, default=60, nullable=False)  # in minutes
    status = Column(String, default="HEALTHY", nullable=False)   # HEALTHY, DEFACED, VULNERABLE, WARNING
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="assets")
    snapshots = relationship("Snapshot", back_populates="asset", cascade="all, delete-orphan")
    vulnerability_scans = relationship("VulnerabilityScan", back_populates="asset", cascade="all, delete-orphan")

class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    image_url = Column(String, nullable=False)
    dom_hash = Column(String, nullable=False)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    asset = relationship("Asset", back_populates="snapshots")

class VulnerabilityScan(Base):
    __tablename__ = "vulnerability_scans"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    raw_results = Column(JSON, nullable=False)  # Port scan, SSL details, headers, outdated software
    severity_score = Column(Float, default=0.0, nullable=False)  # Threat scoring: 0-10 scale
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    asset = relationship("Asset", back_populates="vulnerability_scans")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # System actions might not have a user
    action = Column(String, nullable=False)
    ip_address = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    metadata_json = Column(JSON, nullable=True)  # Renamed metadata to metadata_json to avoid SQLAlchemy namespace conflicts
    chain_hash = Column(String, unique=True, index=True, nullable=False)

    user = relationship("User", back_populates="audit_logs")
