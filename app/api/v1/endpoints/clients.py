from typing import Any, List
from pydantic import UUID4
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models, schemas
from app.api import deps

router = APIRouter()

@router.get("/", response_model=List[schemas.client.Client])
def read_clients(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve clients.
    """
    clients = db.query(models.Client).offset(skip).limit(limit).all()
    return clients

@router.post("/", response_model=schemas.client.Client)
def create_client(
    *,
    db: Session = Depends(deps.get_db),
    client_in: schemas.client.ClientCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new client.
    """
    client = models.Client(
        name=client_in.name,
        industry=client_in.industry,
        status=client_in.status,
        mrr=client_in.mrr,
        contact_email=client_in.contact_email,
        projects_active=client_in.projects_active,
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client

@router.get("/{id}", response_model=schemas.client.Client)
def read_client(
    *,
    db: Session = Depends(deps.get_db),
    id: UUID4,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get client by ID.
    """
    client = db.query(models.Client).filter(models.Client.id == id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client

@router.post("/{client_id}/reports", response_model=schemas.client.Report)
def create_report_for_client(
    *,
    db: Session = Depends(deps.get_db),
    client_id: str,
    report_in: schemas.client.ReportCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new report for a client.
    """
    client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
        
    report = models.Report(
        client_id=client.id,
        title=report_in.title,
        module=report_in.module,
        size_mb=report_in.size_mb,
        file_type=report_in.file_type
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report

@router.put("/{id}", response_model=schemas.client.Client)
def update_client(
    *,
    db: Session = Depends(deps.get_db),
    id: UUID4,
    client_in: schemas.client.ClientUpdate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Update a client.
    """
    client = db.query(models.Client).filter(models.Client.id == id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    update_data = client_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(client, field, update_data[field])
        
    db.add(client)
    db.commit()
    db.refresh(client)
    return client

@router.delete("/{id}", response_model=schemas.client.Client)
def delete_client(
    *,
    db: Session = Depends(deps.get_db),
    id: UUID4,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Delete a client.
    """
    client = db.query(models.Client).filter(models.Client.id == id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    db.delete(client)
    db.commit()
    return client
