import os
import io
import base64
import random
from datetime import datetime
from PIL import Image, ImageDraw, ImageFilter

from app.database.database import SessionLocal
from app.models.user import User
from app.models.patient import Patient
from app.models.screening import Screening
from app.services.auth_service import hash_password
from app.services.ml_service import predict_with_gradcam, FUNDUS_DIR, GRADCAM_DIR


def _generate_synthetic_fundus(severity=0, seed=42):
    random.seed(seed)
    w, h = 512, 512
    img = Image.new("RGB", (w, h), color=(10, 10, 15))
    draw = ImageDraw.Draw(img)

    # Retinal circle
    cx, cy, r = w // 2, h // 2, 230
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(168, 50, 25))

    # Gradient texture
    for rad in range(r, 0, -4):
        ratio = rad / r
        red = int(140 + 60 * ratio)
        green = int(35 + 30 * ratio)
        blue = int(15 + 15 * ratio)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(red, green, blue))

    # Optic disc (nasal side)
    od_x, od_y = cx - 110, cy
    od_r = 38
    draw.ellipse([od_x - od_r, od_y - od_r, od_x + od_r, od_y + od_r], fill=(245, 215, 120))
    draw.ellipse([od_x - od_r // 2, od_y - od_r // 2, od_x + od_r // 2, od_y + od_r // 2], fill=(255, 240, 170))

    # Macula (temporal side)
    mac_x, mac_y = cx + 80, cy + 10
    draw.ellipse([mac_x - 30, mac_y - 30, mac_x + 30, mac_y + 30], fill=(130, 30, 15))
    draw.ellipse([mac_x - 10, mac_y - 10, mac_x + 10, mac_y + 10], fill=(95, 20, 10))

    # Add lesions based on severity
    if severity >= 1:
        for _ in range(12 * severity):
            lx = cx + random.randint(-150, 150)
            ly = cy + random.randint(-150, 150)
            if (lx - cx) ** 2 + (ly - cy) ** 2 < (r - 20) ** 2:
                draw.ellipse([lx - 2, ly - 2, lx + 2, ly + 2], fill=(70, 5, 5))

    if severity >= 2:
        for _ in range(10 * severity):
            lx = cx + random.randint(-120, 140)
            ly = cy + random.randint(-120, 140)
            if (lx - cx) ** 2 + (ly - cy) ** 2 < (r - 30) ** 2:
                draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(250, 245, 140))

    if severity >= 3:
        for _ in range(7):
            lx = cx + random.randint(-130, 130)
            ly = cy + random.randint(-130, 130)
            hr = random.randint(5, 12)
            draw.ellipse([lx - hr, ly - hr, lx + hr, ly + hr], fill=(80, 10, 10))

    if severity >= 4:
        nv_x, nv_y = od_x + 30, od_y - 20
        for _ in range(18):
            nx2 = nv_x + random.randint(-25, 25)
            ny2 = nv_y + random.randint(-25, 25)
            draw.line([nv_x, nv_y, nx2, ny2], fill=(130, 15, 15), width=2)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.7))
    return img


def ensure_seed_data():
    """Ensure essential demo users and sample records exist in the database."""
    db = SessionLocal()
    try:
        # 1. Ensure the 4 core demo users
        demo_users = [
            {
                "name": "System Administrator",
                "email": "admin@visionx.com",
                "password": "admin123",
                "role": "admin"
            },
            {
                "name": "Dr. Sarah Chen, MD (Retina Specialist)",
                "email": "doctor@visionx.com",
                "password": "doctor123",
                "role": "doctor"
            },
            {
                "name": "Alex Miller (Screening Staff)",
                "email": "staff@visionx.com",
                "password": "staff123",
                "role": "staff"
            },
            {
                "name": "John Doe (Patient)",
                "email": "patient@visionx.com",
                "password": "patient123",
                "role": "patient",
                "gender": "Male",
                "phone": "+1 (555) 234-5678",
                "date_of_birth": datetime(1972, 4, 15).date(),
                "diabetes_type": "Type 2 (8 years)",
                "medical_history": "Hypertension, HbA1c 7.8%, Type 2 diabetes diagnosed 2018."
            }
        ]

        patient_user = None
        for u_data in demo_users:
            existing = db.query(User).filter(User.email == u_data["email"]).first()
            if not existing:
                print(f"[Seed] Creating demo user: {u_data['email']} ({u_data['role']})")
                user = User(
                    name=u_data["name"],
                    email=u_data["email"],
                    password_hash=hash_password(u_data["password"]),
                    role=u_data["role"]
                )
                db.add(user)
                db.flush()

                if u_data["role"] == "patient":
                    pat = Patient(
                        user_id=user.id,
                        patient_id=f"P-{user.id:06d}",
                        name=u_data["name"],
                        gender=u_data.get("gender"),
                        phone=u_data.get("phone"),
                        date_of_birth=u_data.get("date_of_birth"),
                        diabetes_type=u_data.get("diabetes_type"),
                        medical_history=u_data.get("medical_history")
                    )
                    db.add(pat)
                    patient_user = user
                db.commit()
            else:
                if u_data["role"] == "patient":
                    patient_user = existing
                    if not existing.patient:
                        pat = Patient(
                            user_id=existing.id,
                            patient_id=f"P-{existing.id:06d}",
                            name=existing.name,
                            gender=u_data.get("gender"),
                            phone=u_data.get("phone"),
                            date_of_birth=u_data.get("date_of_birth"),
                            diabetes_type=u_data.get("diabetes_type"),
                            medical_history=u_data.get("medical_history")
                        )
                        db.add(pat)
                        db.commit()

        # 2. Ensure sample clinical patients exist for Screening Staff
        sample_patients = [
            {
                "name": "Sunita Deshmukh",
                "patient_id": "P-000010",
                "gender": "Female",
                "phone": "+91 98765 43210",
                "date_of_birth": datetime(1978, 6, 22).date(),
                "diabetes_type": "Type 2 (12 yrs)",
                "medical_history": "Uncontrolled diabetes, HbA1c 9.1%, Mild peripheral neuropathy."
            },
            {
                "name": "Ramesh Patel",
                "patient_id": "P-000011",
                "gender": "Male",
                "phone": "+91 98234 56789",
                "date_of_birth": datetime(1964, 11, 5).date(),
                "diabetes_type": "Type 2 (15 yrs)",
                "medical_history": "Hypertension, HbA1c 8.4%, Early background retinopathy noted 2024."
            },
            {
                "name": "Priya Sharma",
                "patient_id": "P-000012",
                "gender": "Female",
                "phone": "+91 97123 45678",
                "date_of_birth": datetime(1982, 3, 14).date(),
                "diabetes_type": "Type 1 (8 yrs)",
                "medical_history": "Insulin pump user, HbA1c 7.2%, Annual screening."
            }
        ]

        for p_data in sample_patients:
            pat_existing = db.query(Patient).filter(Patient.patient_id == p_data["patient_id"]).first()
            if not pat_existing:
                print(f"[Seed] Creating sample patient: {p_data['name']} ({p_data['patient_id']})")
                new_pat = Patient(
                    patient_id=p_data["patient_id"],
                    name=p_data["name"],
                    gender=p_data["gender"],
                    phone=p_data["phone"],
                    date_of_birth=p_data["date_of_birth"],
                    diabetes_type=p_data["diabetes_type"],
                    medical_history=p_data["medical_history"]
                )
                db.add(new_pat)
        db.commit()

        # 3. Ensure at least sample screenings for Doctor Triage & Patient Portal
        screenings_count = db.query(Screening).count()
        if screenings_count == 0:
            print("[Seed] Seeding sample retinal screenings with Grad-CAM heatmaps...")
            doctor_user = db.query(User).filter(User.role == "doctor").first()
            staff_user = db.query(User).filter(User.role == "staff").first()

            pat_sunita = db.query(Patient).filter(Patient.patient_id == "P-000010").first()
            pat_ramesh = db.query(Patient).filter(Patient.patient_id == "P-000011").first()
            pat_john = db.query(Patient).filter(Patient.user_id == (patient_user.id if patient_user else None)).first()

            samples_to_create = []
            if pat_sunita:
                samples_to_create.append((pat_sunita, 4, "Right Eye", "Proliferative Diabetic Retinopathy", "URGENT", "PENDING_REVIEW"))
                samples_to_create.append((pat_sunita, 3, "Left Eye", "Severe Diabetic Retinopathy", "HIGH", "PENDING_REVIEW"))
            if pat_ramesh:
                samples_to_create.append((pat_ramesh, 2, "Right Eye", "Moderate Diabetic Retinopathy", "MEDIUM", "PENDING_REVIEW"))
            if pat_john:
                samples_to_create.append((pat_john, 1, "Right Eye", "Mild Diabetic Retinopathy", "ROUTINE", "REVIEWED"))

            for idx, (p_rec, sev, eye, pred, prio, st) in enumerate(samples_to_create):
                try:
                    synth_fundus = _generate_synthetic_fundus(severity=sev, seed=200 + idx)
                    ml_res = predict_with_gradcam(synth_fundus, save_files=True)

                    image_filename = os.path.basename(ml_res["image_path"])
                    scr = Screening(
                        patient_id=p_rec.id,
                        image_filename=image_filename,
                        image_path=ml_res["image_path"],
                        gradcam_path=ml_res["gradcam_path"],
                        image_b64=ml_res.get("image_b64"),
                        gradcam_b64=ml_res.get("gradcam_b64"),
                        prediction=pred,
                        confidence=ml_res["confidence"],
                        severity_level=sev,
                        priority=prio,
                        status=st,
                        eye_side=eye,
                        doctor_notes="Confirmed severe retinopathy markers. Immediate follow-up required." if st == "REVIEWED" else None,
                        prescribed_medication="Ranibizumab 0.5mg intravitreal injection" if st == "REVIEWED" else None,
                        treatment_plan="Laser photocoagulation scheduled." if st == "REVIEWED" else None,
                        reviewed_by_doctor_id=doctor_user.id if (st == "REVIEWED" and doctor_user) else None,
                        reviewed_at=datetime.utcnow() if st == "REVIEWED" else None,
                        screened_by_id=staff_user.id if staff_user else None
                    )
                    db.add(scr)
                except Exception as ex:
                    print(f"[Seed] Notice generating sample screening: {ex}")
            db.commit()
            print("[Seed] Sample retinal screenings seeded successfully.")
        else:
            # Fast ID-only check so we don't load MEDIUMTEXT blobs needlessly
            missing_ids = db.query(Screening.id).filter(
                (Screening.image_b64 == None) | (Screening.gradcam_b64 == None)
            ).all()
            if missing_ids:
                ids_list = [row[0] for row in missing_ids]
                missing_imgs = db.query(Screening).filter(Screening.id.in_(ids_list)).all()
                print(f"[Seed] Backfilling persistent DB images for {len(missing_imgs)} screenings...")
                for idx, s in enumerate(missing_imgs):
                    try:
                        # Try reading from local disk first
                        f_name = os.path.basename(s.image_path) if s.image_path else None
                        g_name = os.path.basename(s.gradcam_path) if s.gradcam_path else None
                        f_disk = os.path.join(FUNDUS_DIR, f_name) if f_name else None
                        g_disk = os.path.join(GRADCAM_DIR, g_name) if g_name else None

                        if f_disk and os.path.exists(f_disk) and g_disk and os.path.exists(g_disk):
                            if not s.image_b64:
                                with Image.open(f_disk) as im:
                                    im = im.convert("RGB")
                                    im.thumbnail((512, 512), Image.Resampling.LANCZOS)
                                    buf = io.BytesIO()
                                    im.save(buf, format="JPEG", quality=85)
                                    s.image_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                            if not s.gradcam_b64:
                                with Image.open(g_disk) as gim:
                                    gim = gim.convert("RGB")
                                    gim.thumbnail((512, 512), Image.Resampling.LANCZOS)
                                    buf2 = io.BytesIO()
                                    gim.save(buf2, format="JPEG", quality=85)
                                    s.gradcam_b64 = base64.b64encode(buf2.getvalue()).decode("ascii")
                        else:
                            # Cloud container lacks local files: regenerate synthetic retinal image + Grad-CAM
                            synth = _generate_synthetic_fundus(severity=s.severity_level or 0, seed=300 + s.id + idx)
                            ml_res = predict_with_gradcam(synth, save_files=True)
                            s.image_path = ml_res["image_path"]
                            s.gradcam_path = ml_res["gradcam_path"]
                            s.image_b64 = ml_res["image_b64"]
                            s.gradcam_b64 = ml_res["gradcam_b64"]
                    except Exception as ex:
                        print(f"[Seed] Notice backfilling screening #{s.id}: {ex}")
                db.commit()
                print("[Seed] Backfilled screening images cleanly.")

    except Exception as e:
        db.rollback()
        print(f"[Seed] Error ensuring seed data: {e}")
    finally:
        db.close()
