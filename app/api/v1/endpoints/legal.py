from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models
from app.api import deps
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/dashboard", response_model=Dict[str, Any])
def get_legal_dashboard(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve aggregated data for the Legal Dashboard
    """
    # 1. Monthly Risk Exposure (mocked logic based on DB structure)
    # Group risk scores by day over the last 30 days
    risk_history = [
        {"day": "1", "score": 24}, {"day": "5", "score": 35}, {"day": "10", "score": 28},
        {"day": "15", "score": 42}, {"day": "20", "score": 38}, {"day": "25", "score": 55}, {"day": "30", "score": 45}
    ]

    # 2. Threat Vectors (Radar chart data)
    categories = db.query(
        models.RiskScore.category,
        func.avg(models.RiskScore.score).label('avg_score')
    ).group_by(models.RiskScore.category).all()
    
    threat_vectors = [{"subject": c[0], "A": float(c[1]), "fullMark": 100} for c in categories]
    if not threat_vectors:
        # Default placeholder if db is empty
        threat_vectors = [
            {"subject": "Financial", "A": 0, "fullMark": 100},
            {"subject": "Operational", "A": 0, "fullMark": 100},
            {"subject": "Compliance", "A": 0, "fullMark": 100},
            {"subject": "Reputational", "A": 0, "fullMark": 100},
        ]

    # 3. Clause Recognition Volumes
    clause_data = db.query(
        models.Clause.clause_type,
        func.sum(models.Clause.count).label('total_count')
    ).group_by(models.Clause.clause_type).all()
    
    clause_volumes = [{"name": c[0], "volume": int(c[1])} for c in clause_data]
    if not clause_volumes:
        clause_volumes = [
            {"name": "Liability", "volume": 0},
            {"name": "Termination", "volume": 0},
            {"name": "Payment", "volume": 0},
            {"name": "Confidentiality", "volume": 0}
        ]

    # 4. Ingestion Log Document tracking
    docs = db.query(models.Document).order_by(models.Document.uploaded_at.desc()).limit(5).all()
    documents = [
        {
            "id": str(d.id),
            "name": d.name,
            "type": d.type,
            "status": d.status,
            "risk": d.risk_level,
            "nodes": d.nodes_count,
            "timestamp": d.uploaded_at.strftime("%Y-%m-%d %H:%M:%S")
        } for d in docs
    ]

    return {
        "monthly_risk_exposure": risk_history,
        "threat_vectors": threat_vectors,
        "clause_volumes": clause_volumes,
        "documents": documents
    }
