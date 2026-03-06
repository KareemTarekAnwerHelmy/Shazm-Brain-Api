import sys
sys.path.append('/opt/shazm-brain-api')

from app.db.session import SessionLocal
from app.models.system_setting import SystemSetting

db = SessionLocal()
try:
    settings = [
        SystemSetting(key="generator_hf_url", value="https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell", description="Hugging Face API URL"),
        SystemSetting(key="generator_hf_key", value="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", description="Hugging Face API Key"),
        SystemSetting(key="generator_delay_seconds", value="7.0", description="Delay between prompts in seconds")
    ]
    
    for setting_in in settings:
        existing = db.query(SystemSetting).filter_by(key=setting_in.key).first()
        if existing:
            existing.value = setting_in.value
            existing.description = setting_in.description
        else:
            db.add(setting_in)
            
    db.commit()
    print("Database seeded successfully with default settings.")
except Exception as e:
    print(f"Error seeding database: {e}")
finally:
    db.close()
