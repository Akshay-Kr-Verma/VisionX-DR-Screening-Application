from datetime import datetime
import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.user import User
from app.models.patient import Patient
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    VerifyDoctorRequest,
    VerifyStaffRequest,
    VerifyPatientRequest
)
from app.services.auth_service import (
    hash_password,
    verify_password
)
from app.services.jwt_service import create_access_token
from app.services.registry_service import (
    verify_doctor_nmc,
    verify_staff_credential,
    verify_patient_identity
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


def _generate_next_patient_id(db: Session) -> str:
    """Generate a unique sequential patient ID like P-000007."""
    all_patients = db.query(Patient.patient_id).all()
    max_num = 0
    for (pid,) in all_patients:
        if pid and pid.startswith("P-"):
            try:
                num = int(pid[2:])
                if num > max_num:
                    max_num = num
            except ValueError:
                pass
    return f"P-{max_num + 1:06d}"


# ============================================================
# MEDICAL REGISTRY VERIFICATION ENDPOINTS (NMC / AHPC / ABDM)
# ============================================================

@router.post("/verify-doctor-license")
def verify_doctor_license(data: VerifyDoctorRequest):
    """
    Verifies doctor's registration against the National Medical Commission (NMC)
    or State Medical Council (SMC) registry.
    """
    res = verify_doctor_nmc(data.nmc_number)
    if not res["verified"]:
        raise HTTPException(
            status_code=400,
            detail=res["message"]
        )
    return res


@router.post("/verify-staff-credential")
def verify_staff_license(data: VerifyStaffRequest):
    """
    Verifies screening staffer's qualification against the Allied & Healthcare
    Professionals Council (AHPC) and National Ophthalmic Assistant registry.
    """
    res = verify_staff_credential(data.staff_license_id, data.hospital_facility_id)
    if not res["verified"]:
        raise HTTPException(
            status_code=400,
            detail=res["message"]
        )
    return res


@router.post("/verify-patient-identity")
def verify_patient_id(data: VerifyPatientRequest):
    """
    Validates Indian patient health identity (12-digit Aadhaar / 14-digit ABHA)
    aligned with Ayushman Bharat Digital Mission (ABDM).
    """
    res = verify_patient_identity(data.aadhaar_number, data.abha_id, data.phone)
    if not res["verified"]:
        raise HTTPException(
            status_code=400,
            detail=res["message"]
        )
    return res


# ============================================================
# DEMO USERS HELPER (Quick login & testing)
# ============================================================

@router.get("/demo-users")
def get_demo_users():
    return [
        {
            "role": "admin",
            "name": "System Administrator",
            "email": "admin@visionx.com",
            "password": "admin123",
            "badge": "Full Governance & Hospital Admin"
        },
        {
            "role": "doctor",
            "name": "Dr. Sarah Chen, MD",
            "email": "doctor@visionx.com",
            "password": "doctor123",
            "badge": "NMC Registered Vitreo-Retina Specialist"
        },
        {
            "role": "staff",
            "name": "Alex Miller",
            "email": "staff@visionx.com",
            "password": "staff123",
            "badge": "Certified Ophthalmic Officer (COO)"
        },
        {
            "role": "patient",
            "name": "John Doe",
            "email": "patient@visionx.com",
            "password": "patient123",
            "badge": "ABDM Registered Retinal Patient"
        }
    ]


# ============================================================
# ROLE-BASED PROFESSIONAL & PATIENT REGISTRATION
# ============================================================

@router.post("/register")
def register_user(
    user_data: RegisterRequest,
    db: Session = Depends(get_db)
):
    clean_email = user_data.email.strip().lower()
    existing_user = db.query(User).filter(
        User.email.ilike(clean_email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email is already registered in the VisionX system."
        )

    role = user_data.role.lower().strip()
    if role not in ["doctor", "staff", "patient"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role specified. Permitted registration roles: 'doctor', 'staff', or 'patient'."
        )

    clean_name = user_data.name.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Full name must be at least 2 characters."
        )

    if len(user_data.password) < 6 or not re.search(r"[A-Za-z]", user_data.password) or not re.search(r"[0-9]", user_data.password):
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 6 characters and contain both letters and numbers."
        )

    # 1. DOCTOR CONSTRAINTS & NMC VERIFICATION
    nmc_num = None
    med_council = None
    doc_qual = None
    doc_spec = None
    verified_stat = "VERIFIED"

    if role == "doctor":
        if not user_data.nmc_number or not user_data.nmc_number.strip():
            raise HTTPException(
                status_code=400,
                detail="Doctor registration requires a valid National Medical Commission (NMC) or State Medical Council registration number."
            )
        v_res = verify_doctor_nmc(user_data.nmc_number)
        if not v_res["verified"]:
            raise HTTPException(
                status_code=400,
                detail=f"Medical Council accreditation verification failed: {v_res['message']}"
            )
        nmc_num = v_res["nmc_number"]
        existing_nmc = db.query(User).filter(User.nmc_number == nmc_num).first()
        if existing_nmc:
            raise HTTPException(
                status_code=400,
                detail=f"Medical Council ID {nmc_num} is already linked to an active doctor account."
            )
        med_council = user_data.medical_council or v_res.get("medical_council")
        doc_qual = user_data.qualification or v_res.get("qualification")
        doc_spec = user_data.specialization or v_res.get("specialization")
        verified_stat = "NMC_VERIFIED_PRACTITIONER"

    # 2. SCREENING STAFF CONSTRAINTS & AHPC VERIFICATION
    staff_lic = None
    hosp_fac = None
    staff_desig = None

    if role == "staff":
        if not user_data.staff_license_id or not user_data.staff_license_id.strip():
            raise HTTPException(
                status_code=400,
                detail="Staff registration requires a Certified Ophthalmic Officer (COO) or National Ophthalmic Assistant (NOA) license code."
            )
        s_res = verify_staff_credential(
            user_data.staff_license_id,
            user_data.hospital_facility_id,
            require_facility=True
        )
        if not s_res["verified"]:
            raise HTTPException(
                status_code=400,
                detail=f"Staff credential verification failed: {s_res['message']}"
            )
        staff_lic = s_res["staff_license_id"]
        existing_staff = db.query(User).filter(User.staff_license_id == staff_lic).first()
        if existing_staff:
            raise HTTPException(
                status_code=400,
                detail=f"Ophthalmic Staff License {staff_lic} is already linked to an active screener account."
            )
        hosp_fac = s_res.get("hospital_facility_id")
        staff_desig = user_data.designation or s_res.get("designation")
        verified_stat = "AHPC_CERTIFIED_SCREENER"

    # 3. PATIENT CONSTRAINTS & ABDM / PHONE IDENTITY VERIFICATION
    masked_aadhaar = None
    abha_code = None
    verified_phone = user_data.phone

    if role == "patient":
        p_res = verify_patient_identity(user_data.aadhaar_number, user_data.abha_id, user_data.phone)
        if not p_res["verified"]:
            raise HTTPException(
                status_code=400,
                detail=f"Patient identity verification failed: {p_res['message']}"
            )
        masked_aadhaar = p_res.get("masked_aadhaar")
        abha_code = p_res.get("abha_id")
        if p_res.get("phone"):
            verified_phone = p_res.get("phone")
        verified_stat = "ABDM_VERIFIED_CITIZEN"

    # Create User Record
    hashed_password = hash_password(user_data.password)

    new_user = User(
        name=clean_name,
        email=clean_email,
        password_hash=hashed_password,
        role=role,
        nmc_number=nmc_num,
        medical_council=med_council,
        qualification=doc_qual,
        specialization=doc_spec,
        staff_license_id=staff_lic,
        hospital_facility_id=hosp_fac,
        designation=staff_desig,
        verified_status=verified_stat
    )

    db.add(new_user)

    try:
        db.flush()

        patient_dict = None
        # If registering as a patient, generate patient profile
        if role == "patient":
            patient_id = _generate_next_patient_id(db)

            dob_val = None
            if user_data.date_of_birth:
                try:
                    dob_val = datetime.strptime(user_data.date_of_birth, "%Y-%m-%d").date()
                except Exception:
                    pass

            new_patient = Patient(
                user_id=new_user.id,
                patient_id=patient_id,
                name=new_user.name,
                gender=user_data.gender or "Unspecified",
                phone=verified_phone,
                date_of_birth=dob_val,
                address=user_data.address,
                diabetes_type=user_data.diabetes_type or "Type 2",
                aadhaar_number=masked_aadhaar,
                abha_id=abha_code
            )

            db.add(new_patient)
            db.flush()
            patient_dict = {
                "id": new_patient.id,
                "patient_id": new_patient.patient_id,
                "name": new_patient.name,
                "aadhaar_number": masked_aadhaar,
                "abha_id": abha_code
            }

        db.commit()
        db.refresh(new_user)

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Unable to complete registration: {str(e)}"
        )

    access_token = create_access_token(
        user_id=new_user.id,
        role=new_user.role
    )

    return {
        "message": f"Successfully registered and verified as {role.capitalize()}.",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "role": new_user.role,
            "verified_status": new_user.verified_status,
            "qualification": new_user.qualification,
            "designation": new_user.designation,
            "nmc_number": new_user.nmc_number,
            "staff_license_id": new_user.staff_license_id
        },
        "patient": patient_dict
    }


# ============================================================
# SECURE LOGIN
# ============================================================

@router.post("/login")
def login_user(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    clean_email = login_data.email.strip().lower()
    user = db.query(User).filter(
        User.email == clean_email
    ).first()

    if not user:
        # Fallback to case-insensitive match
        user = db.query(User).filter(
            User.email.ilike(clean_email)
        ).first()

    if not user or not verify_password(
        login_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    access_token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    patient_data = None
    if user.patient:
        patient_data = {
            "id": user.patient.id,
            "patient_id": user.patient.patient_id,
            "name": user.patient.name,
            "phone": user.patient.phone,
            "gender": user.patient.gender,
            "aadhaar_number": user.patient.aadhaar_number,
            "abha_id": user.patient.abha_id
        }

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "verified_status": user.verified_status,
            "qualification": user.qualification,
            "designation": user.designation,
            "nmc_number": user.nmc_number,
            "staff_license_id": user.staff_license_id
        },
        "patient": patient_data
    }
