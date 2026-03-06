import sys
sys.path.append('/opt/shazm-brain-api')
from app.db.session import engine
from app.db.base import Base
import app.models

Base.metadata.create_all(bind=engine)
print("Tables created successfully.")
