import hashlib
import json
from typing import Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from app.models import AuditLog

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

def calculate_log_hash(
    prev_hash: str,
    user_id: Optional[int],
    action: str,
    ip_address: Optional[str],
    timestamp_str: str,
    metadata_json: Optional[Dict[str, Any]]
) -> str:
    """Computes a SHA-256 hash chaining the previous log with the current record."""
    meta_str = json.dumps(metadata_json, sort_keys=True) if metadata_json else "{}"
    payload = f"{prev_hash}|{user_id}|{action}|{ip_address}|{timestamp_str}|{meta_str}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def log_action(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    metadata_json: Optional[Dict[str, Any]] = None
) -> AuditLog:
    """Creates a new audit log and cryptographically chains it to the last log."""
    # 1. Fetch the last log entry to get the previous chain_hash
    last_log = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev_hash = last_log.chain_hash if last_log else GENESIS_HASH

    # Create the instance
    log_entry = AuditLog(
        user_id=user_id,
        action=action,
        ip_address=ip_address,
        metadata_json=metadata_json,
        chain_hash="PENDING"  # Place holder while db timestamps are generated
    )
    
    # We flush the db session to populate timestamps and defaults before calculating hash
    db.add(log_entry)
    db.flush()

    # Calculate actual hash using the database-assigned timestamp
    timestamp_str = log_entry.timestamp.isoformat()
    chain_hash = calculate_log_hash(
        prev_hash=prev_hash,
        user_id=log_entry.user_id,
        action=log_entry.action,
        ip_address=log_entry.ip_address,
        timestamp_str=timestamp_str,
        metadata_json=log_entry.metadata_json
    )
    
    log_entry.chain_hash = chain_hash
    db.commit()
    db.refresh(log_entry)
    return log_entry

def verify_audit_trail(db: Session) -> Tuple[bool, List[int]]:
    """
    Verifies the integrity of the audit logs chain.
    Returns:
        (is_valid, list_of_corrupted_ids)
    """
    logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    corrupted_ids = []
    
    current_prev_hash = GENESIS_HASH
    
    for log in logs:
        timestamp_str = log.timestamp.isoformat()
        expected_hash = calculate_log_hash(
            prev_hash=current_prev_hash,
            user_id=log.user_id,
            action=log.action,
            ip_address=log.ip_address,
            timestamp_str=timestamp_str,
            metadata_json=log.metadata_json
        )
        
        if log.chain_hash != expected_hash:
            corrupted_ids.append(log.id)
            # Break early or continue tracking to see if the whole remaining chain is broken
            # For chaining verification, once a link is broken, all subsequent links will fail 
            # if we use the recorded database chain_hash as the prev_hash for the next check,
            # or we can try to re-synchronize. We will just report this ID as corrupted.
            # To isolate, we use the expected_hash or the recorded hash to continue.
            # Here we continue with the recorded hash to find specific modified items.
            current_prev_hash = log.chain_hash
        else:
            current_prev_hash = log.chain_hash

    return (len(corrupted_ids) == 0, corrupted_ids)
