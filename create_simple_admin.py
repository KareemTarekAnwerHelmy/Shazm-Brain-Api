import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal
from app.models.user import User
from app.core.security import get_password_hash

def run():
    db = SessionLocal()
    
    email = "admin"
    password = "admin"
    
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        print(f"User {email} already exists. Updating password...")
        user.hashed_password = get_password_hash(password)
        db.commit()
        print("Password updated.")
    else:
        print(f"Creating new user {email}...")
        user = User(
            email=email,
            full_name="Admin",
            hashed_password=get_password_hash(password),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"User created with ID {user.id}")
        
    db.close()

if __name__ == "__main__":
    run()
