from typing import Any, List
from pydantic import UUID4
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import httpx
import os
import io
import json
import uuid
import zipfile

from app import models, schemas
from app.api import deps
from app.db.session import SessionLocal

router = APIRouter()

from app.core.config import settings

# Hugging Face API Configuration
HF_API_URL = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
HF_API_KEY = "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"
GENERATIONS_DIR = "/opt/shazm-brain-api/generations"

os.makedirs(GENERATIONS_DIR, exist_ok=True)

def generate_images_with_hf(job_id: str, prompts: List[str], images_per_prompt: int, aspect_ratio: str):
    """Background task to generate images using Hugging Face API directly"""
    db = SessionLocal()
    try:
        job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
        if not job:
            return

        # Fetch dynamic settings
        def get_setting(key: str, default: str) -> str:
            s = db.query(models.system_setting.SystemSetting).filter(models.system_setting.SystemSetting.key == key).first()
            return s.value if s else default

        hf_url = get_setting("generator_hf_url", HF_API_URL)
        hf_key = get_setting("generator_hf_key", HF_API_KEY)
        delay_seconds = float(get_setting("generator_delay_seconds", "7.0"))

        headers = {"Authorization": f"Bearer {hf_key}"}
        
        import time
        for i, prompt in enumerate(prompts):
            if i > 0:
                time.sleep(delay_seconds)
            for _ in range(images_per_prompt):
                payload = {
                    "inputs": prompt,
                    "parameters": {
                        "guidance_scale": 7.5,
                        "num_inference_steps": 4
                    }
                }
                
                max_retries = 10
                success = False
                for attempt in range(max_retries):
                    try:
                        response = httpx.post(hf_url, headers=headers, json=payload, timeout=60.0)
                        response.raise_for_status()
                        
                        image_bytes = response.content
                        
                        filename = f"{uuid.uuid4()}.jpg"
                        filepath = os.path.join(GENERATIONS_DIR, filename)
                        
                        with open(filepath, "wb") as f:
                            f.write(image_bytes)
                            
                        image_url = f"/api/v1/generator/image/{filename}"
                        
                        db_img = models.GeneratedImage(
                            job_id=job.id,
                            prompt=prompt,
                            image_url=image_url
                        )
                        db.add(db_img)
                        db.commit()
                        db.refresh(job)
                        success = True
                        break  # Break out of retry loop on success
                    except httpx.HTTPStatusError as e:
                        if e.response.status_code == 429:
                            print(f"[Attempt {attempt+1}] Rate limited from HF. Sleeping for 10s...")
                            time.sleep(10)
                        else:
                            print(f"[Attempt {attempt+1}] HTTP Error: {e}")
                            time.sleep(5)
                    except Exception as e:
                        print(f"Error generating image for prompt '{prompt}' on attempt {attempt+1}: {e}")
                        time.sleep(5)
                
                if not success:
                    print(f"Skipping image for prompt '{prompt}' after {max_retries} failed attempts.")
                    continue

        # Finish the job cleanly even if some skipped
        db.refresh(job)
        if len(job.images) == 0 and job.total_prompts > 0:
            job.status = "failed"
        else:
            job.status = "completed"
            
        job.completed_at = func.now()
        db.commit()
    finally:
        db.close()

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
        status="processing",
        user_id=current_user.id
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Trigger HF generation in background
    background_tasks.add_task(
        generate_images_with_hf, 
        job_id=str(job.id), 
        prompts=job_in.prompts, 
        images_per_prompt=job_in.images_per_prompt, 
        aspect_ratio=job_in.aspect_ratio
    )

    return job

@router.get("/image/{filename}")
async def get_generated_image(filename: str) -> Any:
    """
    Serve locally generated images.
    """
    file_path = os.path.join(GENERATIONS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")
    
    return FileResponse(file_path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=31536000"})

@router.get("/proxy-image")
async def proxy_image(url: str) -> Any:
    """
    Proxies an external image URL and ensures it's served as image/webp.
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

@router.get("/history", response_model=List[schemas.generator.GenerationJob])
def get_user_history(
    *,
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Get generation history for current user. (Locked to own sessions only)
    """
    query = db.query(models.GenerationJob).filter(models.GenerationJob.user_id == current_user.id)
        
    jobs = query.order_by(models.GenerationJob.created_at.desc()).offset(skip).limit(limit).all()
    return jobs

@router.delete("/{id}", response_model=schemas.generator.GenerationJob)
def delete_job(
    *,
    db: Session = Depends(deps.get_db),
    id: UUID4,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Delete a generation job (admin or owner only).
    """
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    if current_user.role != "admin" and job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough privileges to delete this job")
        
    # Delete associated files if local
    for img in job.images:
        if not img.image_url.startswith("http"):
            filename = img.image_url.split('/')[-1]
            filepath = os.path.join(GENERATIONS_DIR, filename)
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception as e:
                    print(f"Failed to delete local image {filepath}: {e}")
                    
    db.delete(job)
    db.commit()
    return job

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
    
    if current_user.role != "admin" and job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough privileges to view this job")
        
    return job

@router.get("/{job_id}/download/json")
def download_json(
    *,
    db: Session = Depends(deps.get_db),
    job_id: str,
    current_user: models.User = Depends(deps.get_current_active_user)
) -> Any:
    """Download results as JSON."""
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.role != "admin" and job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough privileges")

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
    job_id: str,
    current_user: models.User = Depends(deps.get_current_active_user)
) -> Any:
    """Download results as a ZIP containing folders per prompt."""
    job = db.query(models.GenerationJob).filter(models.GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    if current_user.role != "admin" and job.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough privileges")
    
    zip_buffer = io.BytesIO()
    
    async with httpx.AsyncClient() as client:
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for i, img in enumerate(job.images):
                prompt_text = img.prompt if img.prompt else f"prompt_{i}"
                folder_name = "".join([c for c in prompt_text if c.isalpha() or c.isdigit() or c==' ']).rstrip()[:30]
                if not folder_name:
                    folder_name = f"prompt_{i}"
                
                try:
                    if img.image_url.startswith("http"):
                        resp = await client.get(img.image_url)
                        if resp.status_code == 200:
                            file_ext = img.image_url.split('.')[-1]
                            if len(file_ext) > 4 or '?' in file_ext:
                                file_ext = 'jpg'
                            file_name = f"{folder_name}/image_{i}.{file_ext}"
                            zip_file.writestr(file_name, resp.content)
                    else:
                        local_filename = img.image_url.split('/')[-1]
                        local_filepath = os.path.join(GENERATIONS_DIR, local_filename)
                        if os.path.exists(local_filepath):
                            with open(local_filepath, "rb") as f:
                                file_ext = local_filename.split('.')[-1]
                                file_name = f"{folder_name}/image_{i}.{file_ext}"
                                zip_file.writestr(file_name, f.read())
                except Exception as e:
                    print(f"Failed to fetch image {img.image_url}: {e}")

    zip_buffer.seek(0)
    
    return StreamingResponse(
        iter([zip_buffer.getvalue()]),
        media_type="application/x-zip-compressed",
        headers={"Content-Disposition": f"attachment; filename=shazam_job_{job_id}.zip"}
    )
