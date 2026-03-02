from typing import Any, List
from pydantic import UUID4
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func
import httpx
import os
import json

from app import models, schemas
from app.api import deps

router = APIRouter()

from app.core.config import settings
# The Webhook URL in n8n where we'll POST jobs. In reality, you'd want this in an env var.
N8N_WEBHOOK_URL = settings.N8N_WEBHOOK_URL

def send_to_n8n(payload: dict):
    """Fire and forget to n8n"""
    try:
        httpx.post(N8N_WEBHOOK_URL, json=payload, timeout=5.0)
    except Exception as e:
        print(f"Failed to trigger n8n: {e}")

@router.post("/start", response_model=schemas.generator.GenerationJob)
async def start_generation_job(
    *,
    db: Session = Depends(deps.get_db),
    job_in: schemas.generator.StartJobRequest,
    background_tasks: BackgroundTasks,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Start a new bulk generation job.
    """
    job = models.GenerationJob(
        total_prompts=len(job_in.prompts),
        images_per_prompt=job_in.images_per_prompt,
        aspect_ratio=job_in.aspect_ratio,
        status="processing"
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Prepare payload for n8n
    n8n_payload = {
        "job_id": str(job.id),
        "prompts": job_in.prompts,
        "imagesPerPrompt": job_in.images_per_prompt,
        "aspectRatio": job_in.aspect_ratio
    }

    # Trigger n8n webhook in background
    background_tasks.add_task(send_to_n8n, n8n_payload)

    return job

@router.get("/proxy-image")
async def proxy_image(url: str) -> Any:
    """
    Proxies an external image URL and ensures it's served as image/webp.
    This fixes MIME type issues with the external file manager.
    """
    if "filemanager.pro-shazmlc.cloud" not in url:
        raise HTTPException(status_code=403, detail="Only images from pro-shazmlc.cloud can be proxied.")
    
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, timeout=10.0, follow_redirects=True)
            if resp.status_code != 200:
                raise HTTPException(status_code=resp.status_code, detail="Failed to fetch image from external source")
            
            return StreamingResponse(
                io.BytesIO(resp.content),
                media_type="image/webp"
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Proxy error: {str(e)}")

@router.get("/{id}", response_model=schemas.generator.GenerationJob)
def read_job(
    *,
    db: Session = Depends(deps.get_db),
    id: UUID4,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Check status of a generation job.
    """
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.post("/webhook/{job_id}")
def receive_n8n_webhook(
    *,
    db: Session = Depends(deps.get_db),
    job_id: str,
    payload: dict
) -> Any:
    """
    Webhook for n8n to send back completed images.
    """
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    success = payload.get("success", False)
    
    if not success:
        job.status = "failed"
        db.commit()
        return {"status": "failed"}

    # N8n will now send single images or small batches as they complete
    images_payload = payload.get("images", [])
    if images_payload:
        new_images = []
        for img in images_payload:
            db_img = models.GeneratedImage(
                job_id=job.id,
                prompt=img.get("prompt"),
                image_url=img.get("url")
            )
            new_images.append(db_img)
        
        if new_images:
            db.add_all(new_images)
            db.commit() # Commit here to get updated count
            db.refresh(job)

    # Check if we've reached the required amount of images
    target_total = job.total_prompts * job.images_per_prompt
    if job.total_prompts > 0 and len(job.images) >= target_total:
        job.status = "completed"
        job.completed_at = func.now()
        db.commit()

    return {"status": "ok"}
from fastapi.responses import StreamingResponse
import io
import zipfile

@router.get("/{job_id}/download/json")
def download_json(
    *,
    db: Session = Depends(deps.get_db),
    job_id: str
) -> Any:
    """Download results as JSON."""
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    data = {
        "job_id": str(job.id),
        "status": job.status,
        "total_prompts": job.total_prompts,
        "images": [{"prompt": img.prompt, "url": img.image_url} for img in job.images]
    }
    
    file_content = json.dumps(data, indent=2, ensure_ascii=False)
    
    return StreamingResponse(
        io.StringIO(file_content),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=shazam_job_{job_id}.json"}
    )

@router.get("/{job_id}/download/zip")
async def download_zip(
    *,
    db: Session = Depends(deps.get_db),
    job_id: str
) -> Any:
    """Download results as a ZIP containing folders per prompt."""
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    import zipfile
    import io
    
    zip_buffer = io.BytesIO()
    
    async with httpx.AsyncClient() as client:
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for i, img in enumerate(job.images):
                # Clean prompt to be a valid folder name
                folder_name = "".join([c for c in img.prompt if c.isalpha() or c.isdigit() or c==' ']).rstrip()[:30]
                if not folder_name:
                    folder_name = f"prompt_{i}"
                
                try:
                    resp = await client.get(img.image_url)
                    if resp.status_code == 200:
                        file_ext = img.image_url.split('.')[-1]
                        if len(file_ext) > 4 or '?' in file_ext:
                            file_ext = 'jpg' # fallback
                        
                        file_name = f"{folder_name}/image_{i}.{file_ext}"
                        zip_file.writestr(file_name, resp.content)
                except Exception as e:
                    print(f"Failed to fetch image {img.image_url}: {e}")

    zip_buffer.seek(0)
    
    return StreamingResponse(
        iter([zip_buffer.getvalue()]),
        media_type="application/x-zip-compressed",
        headers={"Content-Disposition": f"attachment; filename=shazam_job_{job_id}.zip"}
    )
