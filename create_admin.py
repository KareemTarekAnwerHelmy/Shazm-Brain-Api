from app.db.session import SessionLocal
from app.models.user import User
from app.core.security import get_password_hash

def init_db() -> None:
    db = SessionLocal()
    
    # Check if admin already exists
    user = db.query(User).filter(User.email == "admin@shazmlc.com").first()
    
    if not user:
        print("Creating initial Admin user...")
        user = User(
            email="admin@shazmlc.com",
            full_name="System Administrator",
            hashed_password=get_password_hash("ShazmAdmin2026!"),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Admin user created successfully. ID: {user.id}")
    else:
        print("Admin user already exists.")
        
    db.close()

if __name__ == "__main__":
    init_db()
