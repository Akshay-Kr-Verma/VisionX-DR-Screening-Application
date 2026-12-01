from typing import Optional
from pydantic import BaseModel, EmailStr


class VerifyDoctorRequest(BaseModel):
    nmc_number: str


class VerifyStaffRequest(BaseModel):
    staff_license_id: str
    hospital_facility_id: Optional[str] = None


class VerifyPatientRequest(BaseModel):
    aadhaar_number: Optional[str] = None
    abha_id: Optional[str] = None
    phone: Optional[str] = None


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "patient"  # "doctor", "staff", "patient"

    # Doctor credentials (NMC / State Medical Council)
    nmc_number: Optional[str] = None
    medical_council: Optional[str] = None
    qualification: Optional[str] = None
    specialization: Optional[str] = None

    # Staff credentials (Certified Ophthalmic Officer / AHPC)
    staff_license_id: Optional[str] = None
    hospital_facility_id: Optional[str] = None
    designation: Optional[str] = None

    # Patient demographics & identifiers (Aadhaar / ABHA)
    aadhaar_number: Optional[str] = None
    abha_id: Optional[str] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[str] = None
    diabetes_type: Optional[str] = None
    address: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
