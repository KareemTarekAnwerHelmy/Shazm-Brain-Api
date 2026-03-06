from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, Date

from app import models
from app.api import deps
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/dashboard", response_model=Dict[str, Any])
def get_legal_dashboard(
    client_id: Optional[str] = None,
    document_id: Optional[str] = None,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve aggregated data for the Legal Dashboard
    """
    # 1. Monthly Risk Exposure (Real logic based on DB structure)
    # Group risk scores by day over the last 30 days
    risk_history = []
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    
    # Query for daily average risk scores
    day_col = func.cast(models.Document.uploaded_at, Date).label('day_label')
    query = db.query(
        day_col,
        func.avg(models.RiskScore.score).label('avg_score')
    ).join(models.RiskScore).filter(
        models.Document.user_id == current_user.id,
        models.Document.uploaded_at >= thirty_days_ago
    )
    
    if client_id:
        query = query.filter(models.Document.client_id == client_id)
    if document_id:
        query = query.filter(models.Document.id == document_id)
        
    daily_risks = query.group_by(day_col).order_by('day_label').all()
    
    for r in daily_risks:
        risk_history.append({
            "day": r.day_label.strftime("%d"),
            "score": float(r.avg_score)
        })
    
    if not risk_history:
        # Placeholder if no data in last 30 days
        risk_history = [{"day": "1", "score": 0}, {"day": "30", "score": 0}]

    # 2. Threat Vectors (Radar chart data)
    tv_query = db.query(
        models.RiskScore.category,
        func.avg(models.RiskScore.score).label('avg_score')
    ).join(models.Document).filter(
        models.Document.user_id == current_user.id
    )
    
    if client_id:
        tv_query = tv_query.filter(models.Document.client_id == client_id)
    if document_id:
        tv_query = tv_query.filter(models.Document.id == document_id)
        
    categories = tv_query.group_by(models.RiskScore.category).all()
    
    threat_vectors = [{"subject": c[0], "A": float(c[1]), "fullMark": 100} for c in categories]
    if not threat_vectors:
        # Default placeholder if db is empty
        threat_vectors = [
            {"subject": "Financial", "A": 0, "fullMark": 100},
            {"subject": "Operational", "A": 0, "fullMark": 100},
            {"subject": "Compliance", "A": 0, "fullMark": 100},
            {"subject": "Liability", "A": 0, "fullMark": 100},
        ]

    # 3. Clause Recognition Volumes
    cv_query = db.query(
        models.Clause.clause_type,
        func.sum(models.Clause.count).label('total_count')
    ).join(models.Document).filter(
        models.Document.user_id == current_user.id
    )
    
    if client_id:
        cv_query = cv_query.filter(models.Document.client_id == client_id)
    if document_id:
        cv_query = cv_query.filter(models.Document.id == document_id)
        
    clause_data = cv_query.group_by(models.Clause.clause_type).all()
    
    clause_volumes = [{"name": c[0], "volume": int(c[1])} for c in clause_data]
    if not clause_volumes:
        clause_volumes = [
            {"name": "Liability", "volume": 0},
            {"name": "Termination", "volume": 0},
            {"name": "Payment", "volume": 0},
            {"name": "Confidentiality", "volume": 0}
        ]

    # 4. Ingestion Log Document tracking
    doc_query = db.query(models.Document).filter(
        models.Document.user_id == current_user.id
    )
    
    if client_id:
        doc_query = doc_query.filter(models.Document.client_id == client_id)
        
    docs = doc_query.order_by(models.Document.uploaded_at.desc()).limit(10).all()
    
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

    # 5. Calculate Real-time stats for KPI Cards
    # A. Risk Index (Average of all risk scores)
    risk_idx_query = db.query(func.avg(models.RiskScore.score)).join(models.Document).filter(
        models.Document.user_id == current_user.id
    )
    if client_id:
        risk_idx_query = risk_idx_query.filter(models.Document.client_id == client_id)
    if document_id:
        risk_idx_query = risk_idx_query.filter(models.Document.id == document_id)
    
    avg_risk_val = risk_idx_query.scalar() or 0.0
    
    # B. Nodes Mapped (Sum of nodes_count across documents)
    nodes_query = db.query(func.sum(models.Document.nodes_count)).filter(
        models.Document.user_id == current_user.id
    )
    if client_id:
        nodes_query = nodes_query.filter(models.Document.client_id == client_id)
    if document_id:
        nodes_query = nodes_query.filter(models.Document.id == document_id)
    
    total_nodes = nodes_query.scalar() or 0
    
    # C. Anomalies Detected (Count of Risk Scores > 75)
    anomalies_query = db.query(func.count(models.RiskScore.id)).join(models.Document).filter(
        models.Document.user_id == current_user.id,
        models.RiskScore.score > 75
    )
    if client_id:
        anomalies_query = anomalies_query.filter(models.Document.client_id == client_id)
    if document_id:
        anomalies_query = anomalies_query.filter(models.Document.id == document_id)
    
    critical_anomalies = anomalies_query.scalar() or 0
    
    # D. Regulation APIs (Count of unique categories analyzed)
    reg_query = db.query(func.count(func.distinct(models.RiskScore.category))).join(models.Document).filter(
        models.Document.user_id == current_user.id
    )
    if client_id:
        reg_query = reg_query.filter(models.Document.client_id == client_id)
    if document_id:
        reg_query = reg_query.filter(models.Document.id == document_id)
    
    active_regs = reg_query.scalar() or 0

    # 6. Get list of clients for selector
    clients_db = db.query(models.Client).all()
    clients = [{"id": str(c.id), "name": c.name} for c in clients_db]

    return {
        "monthly_risk_exposure": risk_history,
        "threat_vectors": threat_vectors,
        "clause_volumes": clause_volumes,
        "documents": documents,
        "clients": clients,
        "stats": {
            "risk_index": round(float(avg_risk_val), 1),
            "nodes_mapped": f"{total_nodes:,}",
            "anomalies": critical_anomalies,
            "reg_apis": active_regs
        }
    }
