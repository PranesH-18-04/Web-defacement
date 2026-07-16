import os
import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, Base, engine
from app import models, schemas, auth
from app.utils.audit import log_action, verify_audit_trail
from app.utils.workflow import run_asset_scan_workflow
from app.worker import scan_asset_task

# Ensure database tables exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="DefaceGuard Security Platform API",
    description="Multi-tenant defacement detection and vulnerability assessment core backend",
    version="1.0.0"
)

# Setup CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount screenshots static files
os.makedirs(settings.SCREENSHOT_DIR, exist_ok=True)
app.mount("/static/screenshots", StaticFiles(directory=settings.SCREENSHOT_DIR), name="screenshots")

# Serve the built-in HTML dashboard at root "/"
@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    template_path = os.path.join(os.path.dirname(__file__), "templates", "dashboard.html")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>Dashboard Template Not Found</h1>", status_code=404)

# Helper to fetch request IP
def get_request_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"

# ----------------- AUTH ROUTERS -----------------

@app.post("/api/auth/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, request: Request, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user_in.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # If this is the first user in the DB, make them Admin
    user_count = db.query(models.User).count()
    user_role = "ADMIN" if user_count == 0 else user_in.role.upper()
    if user_role not in ["ADMIN", "ENGINEER", "VIEWER"]:
        user_role = "VIEWER"

    hashed_pw = auth.get_password_hash(user_in.password)
    new_user = models.User(
        email=user_in.email,
        password_hash=hashed_pw,
        role=user_role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    log_action(
        db=db,
        action="USER_REGISTER",
        user_id=new_user.id,
        ip_address=get_request_ip(request),
        metadata_json={"email": new_user.email, "role": new_user.role}
    )

    return new_user

@app.post("/api/auth/login", response_model=schemas.Token)
def login(request: Request, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth.create_access_token(data={"sub": user.email, "role": user.role})
    
    log_action(
        db=db,
        action="USER_LOGIN",
        user_id=user.id,
        ip_address=get_request_ip(request),
        metadata_json={"email": user.email}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "email": user.email
    }

# Additional JSON login endpoint for frontend convenience
@app.post("/api/auth/login-json", response_model=schemas.Token)
def login_json(user_credentials: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == user_credentials.email).first()
    if not user or not auth.verify_password(user_credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    access_token = auth.create_access_token(data={"sub": user.email, "role": user.role})
    
    log_action(
        db=db,
        action="USER_LOGIN",
        user_id=user.id,
        ip_address=get_request_ip(request),
        metadata_json={"email": user.email}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "email": user.email
    }

# ----------------- ASSET ROUTERS -----------------

@app.post("/api/assets", response_model=schemas.AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    asset_in: schemas.AssetCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.engineer_or_admin)
):
    # Normalize URL representation
    target_url = asset_in.url.strip()
    if not target_url.startswith("http://") and not target_url.startswith("https://"):
        target_url = "https://" + target_url

    new_asset = models.Asset(
        user_id=current_user.id,
        url=target_url,
        name=asset_in.name,
        scan_interval=asset_in.scan_interval,
        status="HEALTHY"
    )
    db.add(new_asset)
    db.commit()
    db.refresh(new_asset)

    log_action(
        db=db,
        action="ASSET_CREATED",
        user_id=current_user.id,
        ip_address=get_request_ip(request),
        metadata_json={"asset_id": new_asset.id, "name": new_asset.name, "url": new_asset.url}
    )

    # Automatically queue initial scan task
    # Standard fallback: if Redis broker is not running or CELERY is off, run via background task
    try:
        scan_asset_task.delay(new_asset.id)
    except Exception:
        # Fall back to FastAPI background tasks
        background_tasks.add_task(run_asset_scan_workflow, db, new_asset.id)

    return new_asset

@app.get("/api/assets", response_model=List[schemas.AssetResponse])
def list_assets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.all_roles)
):
    # Multi-tenant scoping
    if current_user.role == "ADMIN":
        return db.query(models.Asset).all()
    return db.query(models.Asset).filter(models.Asset.user_id == current_user.id).all()

@app.get("/api/assets/{asset_id}", response_model=schemas.AssetResponse)
def get_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.all_roles)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    # Access enforcement
    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return asset

@app.put("/api/assets/{asset_id}", response_model=schemas.AssetResponse)
def update_asset(
    asset_id: int,
    asset_update: schemas.AssetUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.engineer_or_admin)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
        
    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = asset_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(asset, key, value)
        
    db.commit()
    db.refresh(asset)

    log_action(
        db=db,
        action="ASSET_UPDATED",
        user_id=current_user.id,
        ip_address=get_request_ip(request),
        metadata_json={"asset_id": asset.id, "updates": list(update_data.keys())}
    )

    return asset

@app.delete("/api/assets/{asset_id}", status_code=status.HTTP_200_OK)
def delete_asset(
    asset_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.engineer_or_admin)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
        
    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    name = asset.name
    url = asset.url
    db.delete(asset)
    db.commit()

    log_action(
        db=db,
        action="ASSET_DELETED",
        user_id=current_user.id,
        ip_address=get_request_ip(request),
        metadata_json={"asset_id": asset_id, "name": name, "url": url}
    )

    return {"message": f"Asset {name} successfully deleted"}

# ----------------- SCAN ROUTERS -----------------

@app.post("/api/assets/{asset_id}/scan", response_model=schemas.ScanTriggerResponse)
def trigger_scan(
    asset_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.engineer_or_admin)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    log_action(
        db=db,
        action="SCAN_TRIGGERED_MANUALLY",
        user_id=current_user.id,
        ip_address=get_request_ip(request),
        metadata_json={"asset_id": asset.id, "url": asset.url}
    )

    task_id = "background_task"
    try:
        task = scan_asset_task.delay(asset_id)
        task_id = task.id
    except Exception:
        # Fall back to FastAPI background tasks
        background_tasks.add_task(run_asset_scan_workflow, db, asset_id)

    return {"message": "Scan execution queued successfully", "task_id": task_id}

@app.get("/api/assets/{asset_id}/scans", response_model=List[schemas.VulnerabilityScanResponse])
def get_vulnerability_history(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.all_roles)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
        
    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return db.query(models.VulnerabilityScan).filter(models.VulnerabilityScan.asset_id == asset_id).order_by(models.VulnerabilityScan.created_at.desc()).all()

@app.get("/api/assets/{asset_id}/snapshots", response_model=List[schemas.SnapshotResponse])
def get_snapshots_history(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.all_roles)
):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
        
    if current_user.role != "ADMIN" and asset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
        
    return db.query(models.Snapshot).filter(models.Snapshot.asset_id == asset_id).order_by(models.Snapshot.generated_at.desc()).all()

# ----------------- AUDIT LOG ROUTERS -----------------

@app.get("/api/logs", response_model=List[schemas.AuditLogResponse])
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.admin_only)
):
    """Admin-only access to view platform-wide audit logs."""
    return db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).all()

@app.get("/api/logs/verify")
def verify_logs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.admin_only)
):
    """Admin-only integrity validation of the cryptographic hash chain."""
    is_valid, corrupted_ids = verify_audit_trail(db)
    return {
        "integrity_check_passed": is_valid,
        "corrupted_records_count": len(corrupted_ids),
        "corrupted_record_ids": corrupted_ids
    }

# ----------------- DASHBOARD ROUTERS -----------------

@app.get("/api/dashboard/stats")
def get_dashboard_statistics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.all_roles)
):
    """Collects aggregate status metrics and vulnerability breakdowns for scoping."""
    # Scope to tenant
    if current_user.role == "ADMIN":
        assets_query = db.query(models.Asset)
    else:
        assets_query = db.query(models.Asset).filter(models.Asset.user_id == current_user.id)
        
    assets = assets_query.all()
    total_assets = len(assets)
    
    # Calculate status counts
    status_counts = {"HEALTHY": 0, "DEFACED": 0, "VULNERABLE": 0, "WARNING": 0}
    for asset in assets:
        status_counts[asset.status] = status_counts.get(asset.status, 0) + 1
        
    # Get total vulnerabilities count
    asset_ids = [a.id for a in assets]
    
    # Recent audits
    if current_user.role == "ADMIN":
        recent_audits = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(5).all()
    else:
        recent_audits = db.query(models.AuditLog).filter(models.AuditLog.user_id == current_user.id).order_by(models.AuditLog.timestamp.desc()).limit(5).all()
        
    serialized_audits = []
    for audit in recent_audits:
        serialized_audits.append({
            "id": audit.id,
            "action": audit.action,
            "timestamp": audit.timestamp.isoformat(),
            "email": audit.user.email if audit.user else "System",
            "ip_address": audit.ip_address
        })

    # High severity vulnerability count (based on latest scan severity score >= 7)
    vuln_count = 0
    for asset_id in asset_ids:
        latest_scan = db.query(models.VulnerabilityScan).filter(models.VulnerabilityScan.asset_id == asset_id).order_by(models.VulnerabilityScan.created_at.desc()).first()
        if latest_scan and latest_scan.severity_score >= 4.0:
            vuln_count += 1

    return {
        "total_assets": total_assets,
        "status_distribution": status_counts,
        "vulnerable_assets_count": vuln_count,
        "recent_activities": serialized_audits
    }
