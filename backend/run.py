import os
import uvicorn
from app.database import SessionLocal, Base, engine
from app import models, auth

def init_environment():
    """Ensure folders and SQLite database are initialized before starting."""
    # Ensure static screenshot directory is present
    screenshot_dir = "C:/Users/Yashwanthra/.gemini/antigravity/scratch/deface-guard/backend/static/screenshots"
    os.makedirs(screenshot_dir, exist_ok=True)
    
    # Create DB schemas
    print("[Init] Creating database schema/tables...")
    Base.metadata.create_all(bind=engine)
    
    # Seed default Admin account for immediate access
    db = SessionLocal()
    try:
        admin_email = "admin@defaceguard.local"
        admin = db.query(models.User).filter(models.User.email == admin_email).first()
        if not admin:
            print(f"[Init] Seeding default administrator account: {admin_email}...")
            hashed_pw = auth.get_password_hash("admin123")
            admin_user = models.User(
                email=admin_email,
                password_hash=hashed_pw,
                role="ADMIN"
            )
            db.add(admin_user)
            db.commit()
            print(f"[Init] Seed successful! Credentials: '{admin_email}' / 'admin123'")
        else:
            print(f"[Init] Administrator account '{admin_email}' already configured.")
    except Exception as e:
        print(f"[Init] Seed failed: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_environment()
    print("[Core] Starting DefaceGuard FastAPI core server...")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
