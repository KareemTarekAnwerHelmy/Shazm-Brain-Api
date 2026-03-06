import sys
import os

from dotenv import load_dotenv
load_dotenv("/opt/shazm-brain-api/.env")

sys.path.append('/opt/shazm-brain-api')
from sqlalchemy import text
from app.db.session import engine

with engine.connect() as conn:
    with conn.begin():
        # Safely alter users table
        try:
            conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'user'"))
        except Exception as e:
            print(f"role column may already exist")
            
        try:
            conn.execute(text("ALTER TABLE users ADD COLUMN accessible_modules VARCHAR DEFAULT 'generator'"))
            print("Updated users table successfully.")
        except Exception as e:
            print(f"accessible_modules column may already exist")

        try:
            conn.execute(text("ALTER TABLE generation_jobs ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE"))
            print("Updated generation_jobs table successfully.")
        except Exception as e:
            print(f"GenerationJobs user_id may already exist")
            
print("Schema update finished.")
