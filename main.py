import os
import glob
import time
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import update
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config import DOWNLOADS_DIR
from database import init_db, get_db
from models import (
    StatsDB, APIKeyDB,
    DownloadRequest, CreateAPIKeyRequest, APIKeyResponse, StatsResponse, AdminRequest
)
from downloader import download_media

app = FastAPI(title="Advanced Media Downloader API")

# Setup directories for static and templates
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize DB on startup
@app.on_event("startup")
def on_startup():
    init_db()
    
    # Setup Background Scheduler to clear downloads/ every 15 seconds
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        clear_downloads_folder,
        trigger=IntervalTrigger(seconds=15),
        id='clear_downloads',
        name='Clear downloaded files every 15 seconds',
        replace_existing=True
    )
    scheduler.start()

def clear_downloads_folder():
    files = glob.glob(os.path.join(DOWNLOADS_DIR, '*'))
    for f in files:
        try:
            # Delete only files, ignore directories
            if os.path.isfile(f):
                os.remove(f)
        except Exception as e:
            print(f"Error deleting file {f}: {e}")

# Frontend Routes
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/download/{filename}")
async def fetch_file(filename: str):
    file_path = os.path.join(DOWNLOADS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found or expired")
    return FileResponse(file_path, media_type='application/octet-stream', filename=filename)

# API Routes
@app.post("/api/v1/download")
async def process_download(req: DownloadRequest, db: Session = Depends(get_db)):
    # Verify API Key if provided
    if req.api_key:
        api_key_db = db.query(APIKeyDB).filter(APIKeyDB.key == req.api_key).first()
        if not api_key_db or not api_key_db.is_active:
            raise HTTPException(status_code=403, detail="Invalid or inactive API Key.")
        if api_key_db.request_limit > 0 and api_key_db.requests_used >= api_key_db.request_limit:
            raise HTTPException(status_code=429, detail="API Key request limit exceeded.")
        
        # Increment used requests
        api_key_db.requests_used += 1
        db.commit()

    # Track overall requests
    stats = db.query(StatsDB).first()
    stats.total_requests += 1
    db.commit()

    result = await download_media(req.url)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))

    # Track download and bandwidth
    stats.total_downloads += 1
    file_size_mb = result.get('size_bytes', 0) / (1024 * 1024)
    if file_size_mb > 0:
        stats.total_bandwidth_mb += file_size_mb
    db.commit()

    return {
        "success": True,
        "title": result.get("title"),
        "filename": result.get("filename"),
        "download_url": f"/download/{result.get('filename')}"
    }

# Admin Routes
ADMIN_PASSWORD = "2810"

def verify_admin(password: str):
    if password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Unauthorized admin access.")

@app.post("/api/v1/admin/stats", response_model=StatsResponse)
async def get_stats(req: AdminRequest, db: Session = Depends(get_db)):
    verify_admin(req.admin_password)
    stats = db.query(StatsDB).first()
    return StatsResponse(
        total_downloads=stats.total_downloads,
        total_requests=stats.total_requests,
        total_bandwidth_mb=round(stats.total_bandwidth_mb, 2)
    )

@app.post("/api/v1/admin/keys", response_model=APIKeyResponse)
async def create_api_key(req: CreateAPIKeyRequest, db: Session = Depends(get_db)):
    verify_admin(req.admin_password)
    import secrets
    new_key = secrets.token_hex(16)
    
    db_key = APIKeyDB(
        key=new_key,
        name=req.name,
        request_limit=req.request_limit
    )
    db.add(db_key)
    db.commit()
    db.refresh(db_key)
    
    return APIKeyResponse(
        key=db_key.key,
        name=db_key.name,
        request_limit=db_key.request_limit,
        requests_used=db_key.requests_used,
        is_active=db_key.is_active
    )

@app.post("/api/v1/admin/keys/list")
async def list_api_keys(req: AdminRequest, db: Session = Depends(get_db)):
    verify_admin(req.admin_password)
    keys = db.query(APIKeyDB).all()
    return [
        APIKeyResponse(
            key=k.key,
            name=k.name,
            request_limit=k.request_limit,
            requests_used=k.requests_used,
            is_active=k.is_active
        ) for k in keys
    ]
