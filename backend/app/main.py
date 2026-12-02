
import os
import base64
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.database import Base, engine, get_db

from app.models.user import User
from app.models.patient import Patient
from app.models.screening import Screening

from app.routes.auth import router as auth_router
from app.routes.patient import router as patient_router
from app.routes.screening import router as screening_router
from app.routes.admin import router as admin_router

from app.dependencies.auth import get_current_user
from app.services.seed_service import ensure_seed_data


def _background_startup_tasks():
    try:
        Base.metadata.create_all(bind=engine)
        ensure_seed_data()
    except Exception as _seed_err:
        print(f"[Startup] Warning during seed check: {_seed_err}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run DB check/seeding in background so uvicorn binds $PORT immediately
    threading.Thread(target=_background_startup_tasks, daemon=True).start()
    yield


# --------------------------------------------------
# Upload directories for fundus and Grad-CAM images
# --------------------------------------------------

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BACKEND_DIR, "uploads")

FUNDUS_DIR = os.path.join(UPLOAD_DIR, "fundus")
GRADCAM_DIR = os.path.join(UPLOAD_DIR, "gradcam")

os.makedirs(FUNDUS_DIR, exist_ok=True)
os.makedirs(GRADCAM_DIR, exist_ok=True)


# --------------------------------------------------
# FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="VisionX DR Screening API",
    description=(
        "Backend API for the VisionX Diabetic Retinopathy "
        "Screening Application with Explainability (Grad-CAM) "
        "and Role-Based Healthcare Portals"
    ),
    version="2.0.0",
    lifespan=lifespan
)


# --------------------------------------------------
# CORS configuration
# --------------------------------------------------

# Local and deployed frontend origins
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://vision-x-dr-screening-application.vercel.app",
]

# Add deployed frontend URL through environment variable if set
frontend_url = os.getenv("FRONTEND_URL", "")

if frontend_url:
    deployed_origins = [
        url.strip().rstrip("/")
        for url in frontend_url.split(",")
        if url.strip()
    ]
    allowed_origins.extend(deployed_origins)

# Remove duplicate origins
allowed_origins = list(set(allowed_origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Serve uploaded & DB-persisted fundus / Grad-CAM images
# --------------------------------------------------

@app.get("/uploads/{folder}/{filename}")
def serve_uploaded_image(
    folder: str,
    filename: str,
    db: Session = Depends(get_db)
):
    if folder not in ("fundus", "gradcam"):
        raise HTTPException(status_code=404, detail="Invalid upload directory")

    safe_name = os.path.basename(filename)
    local_path = os.path.join(UPLOAD_DIR, folder, safe_name)

    if os.path.exists(local_path):
        return FileResponse(
            local_path,
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"}
        )

    # Fallback to persistent image stored in TiDB Cloud (survives Render restarts/sleep)
    url_path = f"/uploads/{folder}/{safe_name}"
    if folder == "fundus":
        screening = db.query(Screening).filter(Screening.image_path == url_path).first()
        b64_data = screening.image_b64 if screening else None
    else:
        screening = db.query(Screening).filter(Screening.gradcam_path == url_path).first()
        b64_data = screening.gradcam_b64 if screening else None

    if not b64_data:
        raise HTTPException(status_code=404, detail="Image not found")

    raw_bytes = base64.b64decode(b64_data)

    # Cache back onto container disk for faster subsequent reads
    try:
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, "wb") as f:
            f.write(raw_bytes)
    except Exception:
        pass

    return Response(
        content=raw_bytes,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"}
    )


# --------------------------------------------------
# Register API routers
# --------------------------------------------------

app.include_router(auth_router)
app.include_router(patient_router)
app.include_router(screening_router)
app.include_router(admin_router)


# --------------------------------------------------
# Root endpoint
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "VisionX DR Screening & Explainability API is running",
        "version": "2.0.0",
        "status": "healthy"
    }


# --------------------------------------------------
# Health check endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# --------------------------------------------------
# Current authenticated user profile
# --------------------------------------------------

@app.get("/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    patient_data = None

    if current_user.patient:
        p = current_user.patient

        patient_data = {
            "id": p.id,
            "patient_id": p.patient_id,
            "name": p.name or current_user.name,
            "gender": p.gender,
            "phone": p.phone,
            "date_of_birth": (
                p.date_of_birth.isoformat()
                if p.date_of_birth
                else None
            ),
            "diabetes_type": p.diabetes_type,
            "medical_history": p.medical_history,
            "aadhaar_number": p.aadhaar_number,
            "abha_id": p.abha_id
        }

    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role,
        "verified_status": current_user.verified_status,
        "qualification": current_user.qualification,
        "specialization": current_user.specialization,
        "medical_council": current_user.medical_council,
        "nmc_number": current_user.nmc_number,
        "designation": current_user.designation,
        "staff_license_id": current_user.staff_license_id,
        "hospital_facility_id": current_user.hospital_facility_id,
        "patient": patient_data
    }
