# Shazm Brain API

A well-structured FastAPI project for the Shazm Brain React application.

## Directory Structure

- `app/main.py`: The entry point for the FastAPI application.
- `app/api/`: Contains all API routes.
- `app/core/`: Application settings, security configurations, etc.
- `app/models/`: SQLAlchemy ORM models.
- `app/schemas/`: Pydantic models (schemas) used for data validation and API documentation.
- `app/crud/`: Reusable functions to interact with the database.
- `app/db/`: Database session management and base classes.

## Running the app

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Run the application:
   ```bash
   uvicorn app.main:app --reload
   ```

## Docker

Build and run using Docker:
```bash
docker build -t shazm-brain-api .
docker run -p 8000:8000 shazm-brain-api
```
