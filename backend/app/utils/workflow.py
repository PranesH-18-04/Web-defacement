import os
import shutil
import datetime
from sqlalchemy.orm import Session
from app.config import settings
from app import models
from app.utils.scanner import run_vulnerability_scan
from app.utils.defacement import capture_screenshot_and_dom, compare_screenshots, analyze_defacement
from app.utils.alerts import dispatch_alerts
from app.utils.ai import analyze_vulnerabilities_with_ai
from app.utils.audit import log_action

def run_asset_scan_workflow(db: Session, asset_id: int) -> dict:
    """
    Executes the comprehensive website scan workflow.
    Can be run synchronously, within a FastAPI background task, or in a Celery worker.
    """
    # 1. Fetch asset
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        return {"success": False, "error": f"Asset {asset_id} not found."}

    # Setup directories
    os.makedirs(settings.SCREENSHOT_DIR, exist_ok=True)
    
    timestamp_str = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    latest_filename = f"asset_{asset_id}_latest.png"
    latest_screenshot_path = os.path.join(settings.SCREENSHOT_DIR, latest_filename)

    # 2. Capture screenshot & DOM
    capture_result = capture_screenshot_and_dom(asset.url, latest_screenshot_path)
    current_html = capture_result.get("html", "")
    current_title = capture_result.get("title", "")
    current_dom_hash = capture_result.get("dom_hash", "")
    
    # 3. Handle baseline comparison
    # Fetch baseline snapshot (which is the oldest snapshot)
    baseline_snapshot = db.query(models.Snapshot).filter(models.Snapshot.asset_id == asset_id).order_by(models.Snapshot.id.asc()).first()
    
    similarity_score = 100.0
    deface_report = {
        "status": "HEALTHY",
        "is_defaced": False,
        "visual_similarity": 100.0,
        "findings": []
    }
    
    if not baseline_snapshot:
        # First scan ever -> this is the baseline
        baseline_filename = f"asset_{asset_id}_baseline.png"
        baseline_screenshot_path = os.path.join(settings.SCREENSHOT_DIR, baseline_filename)
        
        # Copy latest to baseline
        if os.path.exists(latest_screenshot_path):
            shutil.copy(latest_screenshot_path, baseline_screenshot_path)
            baseline_url = f"/static/screenshots/{baseline_filename}"
        else:
            baseline_url = ""
            
        # Create Snapshot record
        baseline_db_entry = models.Snapshot(
            asset_id=asset_id,
            image_url=baseline_url or f"/static/screenshots/{latest_filename}",
            dom_hash=current_dom_hash,
            generated_at=datetime.datetime.utcnow()
        )
        db.add(baseline_db_entry)
        db.commit()
        db.refresh(baseline_db_entry)
        baseline_snapshot = baseline_db_entry
        
        # Save historic copy of screenshot
        historic_filename = f"asset_{asset_id}_baseline_{timestamp_str}.png"
        historic_path = os.path.join(settings.SCREENSHOT_DIR, historic_filename)
        if os.path.exists(latest_screenshot_path):
            shutil.copy(latest_screenshot_path, historic_path)
    else:
        # Baseline exists, do visual comparison
        # Find path of baseline snapshot
        baseline_basename = os.path.basename(baseline_snapshot.image_url)
        baseline_path = os.path.join(settings.SCREENSHOT_DIR, baseline_basename)
        
        if os.path.exists(baseline_path) and os.path.exists(latest_screenshot_path):
            similarity_score = compare_screenshots(baseline_path, latest_screenshot_path)
        
        # Simulate baseline HTML for keyword diffing
        # In a real environment, you might store baseline HTML in DB, here we diff current properties
        # Fetching basic comparison findings
        deface_report = analyze_defacement(
            baseline_html="",  # Empty baseline html for simplified run or fetch previous
            current_html=current_html,
            baseline_title=baseline_snapshot.asset.name,  # Fallback to asset name
            current_title=current_title,
            similarity_score=similarity_score
        )

    # 4. Run active vulnerability scan
    scan_report = run_vulnerability_scan(asset.url)
    scan_report["defacement_report"] = deface_report

    # 5. Invoke AI Intelligence Agent (BYOK)
    ai_analysis = None
    if settings.LLM_API_KEY:
        ai_resp = analyze_vulnerabilities_with_ai(scan_report, deface_report)
        if ai_resp.get("success"):
            ai_analysis = ai_resp.get("data")
            # Override security severity if AI threat scoring is returned
            if ai_analysis and "threat_score" in ai_analysis:
                scan_report["severity_score"] = float(ai_analysis["threat_score"])
    
    scan_report["ai_analysis"] = ai_analysis

    # 6. Create historic snapshot
    hist_filename = f"asset_{asset_id}_scan_{timestamp_str}.png"
    hist_path = os.path.join(settings.SCREENSHOT_DIR, hist_filename)
    if os.path.exists(latest_screenshot_path):
        shutil.copy(latest_screenshot_path, hist_path)
        latest_snapshot_url = f"/static/screenshots/{hist_filename}"
    else:
        latest_snapshot_url = ""

    current_snapshot = models.Snapshot(
        asset_id=asset_id,
        image_url=latest_snapshot_url or f"/static/screenshots/{latest_filename}",
        dom_hash=current_dom_hash,
        generated_at=datetime.datetime.utcnow()
    )
    db.add(current_snapshot)

    # 7. Update asset status
    old_status = asset.status
    
    # Severity assessment
    if deface_report["is_defaced"]:
        new_status = "DEFACED"
    elif scan_report["severity_score"] >= 7.0:
        new_status = "VULNERABLE"
    elif scan_report["severity_score"] >= 4.0 or deface_report["status"] == "WARNING":
        new_status = "WARNING"
    else:
        new_status = "HEALTHY"
        
    asset.status = new_status
    db.commit()

    # 8. Create VulnerabilityScan record
    vuln_scan = models.VulnerabilityScan(
        asset_id=asset_id,
        raw_results=scan_report,
        severity_score=scan_report["severity_score"],
        created_at=datetime.datetime.utcnow()
    )
    db.add(vuln_scan)
    db.commit()
    db.refresh(vuln_scan)

    # 9. Audit log entry
    log_metadata = {
        "asset_id": asset_id,
        "url": asset.url,
        "old_status": old_status,
        "new_status": new_status,
        "severity_score": scan_report["severity_score"],
        "is_defaced": deface_report["is_defaced"],
        "findings": deface_report["findings"] + [m["header"] for m in scan_report["header_report"].get("missing", [])]
    }
    
    log_action(
        db=db,
        action="ASSET_SCAN_COMPLETED",
        user_id=None,  # Run by background system worker
        ip_address="127.0.0.1",
        metadata_json=log_metadata
    )

    # 10. Dispatch Alert Notifications
    # Alert on state transition or if status is not HEALTHY
    alert_findings = deface_report["findings"] + [f"Missing {m['header']}" for m in scan_report["header_report"].get("missing", [])]
    if old_status != new_status or new_status in ["DEFACED", "VULNERABLE"]:
        dispatch_alerts(
            asset_name=asset.name,
            url=asset.url,
            status=new_status,
            findings=alert_findings,
            email_recipient=asset.user.email
        )

    return {
        "success": True,
        "status": new_status,
        "severity_score": scan_report["severity_score"],
        "findings": alert_findings,
        "ai_analysis": ai_analysis
    }
