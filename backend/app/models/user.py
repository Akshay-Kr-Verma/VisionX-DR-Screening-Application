from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.database.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(150),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    role = Column(
        String(50),
        nullable=False
    )

    # Accredited Doctor Credentials (NMC / SMC)
    nmc_number = Column(
        String(100),
        nullable=True
    )

    medical_council = Column(
        String(150),
        nullable=True
    )

    qualification = Column(
        String(150),
        nullable=True
    )

    specialization = Column(
        String(150),
        nullable=True
    )

    # Certified Screening Staff Credentials (AHPC / NOA / HFR)
    staff_license_id = Column(
        String(100),
        nullable=True
    )

    hospital_facility_id = Column(
        String(100),
        nullable=True
    )

    designation = Column(
        String(100),
        nullable=True
    )

    verified_status = Column(
        String(50),
        default="VERIFIED",
        nullable=True
    )

    patient = relationship(
        "Patient",
        back_populates="user",
        uselist=False
    )
