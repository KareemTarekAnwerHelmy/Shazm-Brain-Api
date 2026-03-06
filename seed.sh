#!/bin/bash
cd /opt/shazm-brain-api
source venv/bin/activate
python3 init_db.py
python3 seed_settings.py
