import React, { useState } from "react";
import {
  Eye,
  EyeOff,
  Stethoscope,
  ClipboardList,
  User,
  Lock,
  Mail,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Building2,
  Phone,
  CreditCard,
  Award,
  Sparkles,
  FileCheck2
} from "lucide-react";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const formatFetchError = (err) => {
  if (err.message === "Failed to fetch" || err.name === "TypeError") {
    return "Cannot reach the backend server. If using a free backend (e.g. Render), it may take ~45s to wake up on first load, or please verify your backend connection.";
  }
  return err.message;
};

export default function Login({ onLogin }) {
  const [isRegistering, setIsRegistering] = useState(false);

  // Sign In state
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showLoginPwd, setShowLoginPwd] = useState(false);

  // Registration role selector: "patient" | "doctor" | "staff"
  const [regRole, setRegRole] = useState("patient");

  // Common registration fields
  const [registerName, setRegisterName] = useState("");
  const [registerEmail, setRegisterEmail] = useState("");
  const [registerPassword, setRegisterPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showRegPwd, setShowRegPwd] = useState(false);

  // Doctor registration & NMC verification state
  const [nmcNumber, setNmcNumber] = useState("");
  const [medicalCouncil, setMedicalCouncil] = useState("");
  const [qualification, setQualification] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [docHospital, setDocHospital] = useState("");
  const [docRegYear, setDocRegYear] = useState("");
  const [doctorVerified, setDoctorVerified] = useState(false);
  const [verifyingDoctor, setVerifyingDoctor] = useState(false);
  const [docVerifyMsg, setDocVerifyMsg] = useState("");

  // Screening Staff registration & AHPC verification state
  const [staffLicenseId, setStaffLicenseId] = useState("");
  const [hospitalFacilityId, setHospitalFacilityId] = useState("");
  const [staffDesignation, setStaffDesignation] = useState("");
  const [staffFacilityName, setStaffFacilityName] = useState("");
  const [staffVerified, setStaffVerified] = useState(false);
  const [verifyingStaff, setVerifyingStaff] = useState(false);
  const [staffVerifyMsg, setStaffVerifyMsg] = useState("");

  // Patient registration & ABDM identity state
  const [aadhaarNumber, setAadhaarNumber] = useState("");
  const [phone, setPhone] = useState("");
  const [abhaId, setAbhaId] = useState("");
  const [gender, setGender] = useState("Male");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [diabetesType, setDiabetesType] = useState("Type 2");

  // Shared UI status
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const resetRoleVerification = (nextRole) => {
    setRegRole(nextRole);
    setError("");
    setSuccess("");
    setDocVerifyMsg("");
    setStaffVerifyMsg("");
  };

  // ------------------------------------------------------------
  // VERIFY DOCTOR NMC / STATE MEDICAL COUNCIL ID
  // ------------------------------------------------------------
  const handleVerifyDoctor = async (overrideNmc) => {
    const idToVerify = (overrideNmc ?? nmcNumber).trim();
    if (!idToVerify) {
      setError("Please enter your Indian Medical Council / NMC Registration Number.");
      return;
    }
    if (overrideNmc) setNmcNumber(overrideNmc);

    setVerifyingDoctor(true);
    setError("");
    setDocVerifyMsg("");
    setDoctorVerified(false);

    try {
      const res = await fetch(`${API_BASE}/auth/verify-doctor-license`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nmc_number: idToVerify })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Medical Council verification failed.");
      }

      // Auto-fill doctor details fetched from registry
      if (data.doctor_name) setRegisterName(data.doctor_name);
      setMedicalCouncil(data.medical_council || "");
      setQualification(data.qualification || "");
      setSpecialization(data.specialization || "");
      setDocHospital(data.hospital_affiliation || "");
      setDocRegYear(data.year_of_reg || "");
      setNmcNumber(data.nmc_number || idToVerify);
      setDoctorVerified(true);
      setDocVerifyMsg(data.message);
    } catch (err) {
      setError(formatFetchError(err));
      setDoctorVerified(false);
    } finally {
      setVerifyingDoctor(false);
    }
  };

  // ------------------------------------------------------------
  // VERIFY SCREENING STAFF AHPC / COO LICENSE & FACILITY ID
  // ------------------------------------------------------------
  const handleVerifyStaff = async (overrideLicense, overrideFacility) => {
    const lic = (overrideLicense ?? staffLicenseId).trim();
    const fac = (overrideFacility ?? hospitalFacilityId).trim();

    if (!lic) {
      setError("Please enter your Ophthalmic Staff License / AHPC Code.");
      return;
    }
    if (overrideLicense) setStaffLicenseId(overrideLicense);
    if (overrideFacility) setHospitalFacilityId(overrideFacility);

    setVerifyingStaff(true);
    setError("");
    setStaffVerifyMsg("");
    setStaffVerified(false);

    try {
      const res = await fetch(`${API_BASE}/auth/verify-staff-credential`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          staff_license_id: lic,
          hospital_facility_id: fac || null
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Staff accreditation check failed.");
      }

      if (data.staff_name) setRegisterName(data.staff_name);
      setStaffLicenseId(data.staff_license_id || lic);
      setHospitalFacilityId(data.hospital_facility_id || fac);
      setStaffDesignation(data.designation || "");
      setStaffFacilityName(data.facility_name || "");
      setStaffVerified(true);
      setStaffVerifyMsg(data.message);
    } catch (err) {
      setError(formatFetchError(err));
      setStaffVerified(false);
    } finally {
      setVerifyingStaff(false);
    }
  };

  // ------------------------------------------------------------
  // SIGN IN SUBMIT
  // ------------------------------------------------------------
  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    const cleanEmail = email.trim();
    if (!cleanEmail || !password) {
      setError("Please enter your registered email address and password.");
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: cleanEmail, password })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Authentication failed.");
      }
      onLogin(data.access_token, data.user);
    } catch (err) {
      setError(formatFetchError(err));
    } finally {
      setLoading(false);
    }
  };

  // ------------------------------------------------------------
  // CLIENT-SIDE CONSTRAINTS & REGISTRATION SUBMIT
  // ------------------------------------------------------------
  const hasMinLen = registerPassword.length >= 6;
  const hasLetterAndDigit = /[A-Za-z]/.test(registerPassword) && /[0-9]/.test(registerPassword);
  const passwordsMatch = Boolean(registerPassword) && registerPassword === confirmPassword;

  const cleanAadhaar = aadhaarNumber.replace(/[\s-]/g, "");
  const cleanPhone = phone.replace(/[\s+()-]/g, "").replace(/^91(?=\d{10}$)/, "");
  const aadhaarValid = /^[2-9][0-9]{11}$/.test(cleanAadhaar) && new Set(cleanAadhaar).size > 1;
  const phoneValid = /^[6-9][0-9]{9}$/.test(cleanPhone);

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (registerName.trim().length < 2) {
      setError("Please enter a valid full name (minimum 2 characters).");
      return;
    }
    if (!hasMinLen || !hasLetterAndDigit) {
      setError("Password must be at least 6 characters and contain both letters and numbers.");
      return;
    }
    if (!passwordsMatch) {
      setError("Passwords do not match.");
      return;
    }

    // Role-specific prerequisite checks
    if (regRole === "doctor") {
      if (!doctorVerified) {
        setError("You must verify your NMC / State Medical Council Registration Number before completing Doctor registration.");
        return;
      }
    }

    if (regRole === "staff") {
      if (!staffVerified || !hospitalFacilityId.trim()) {
        setError("Screening Staff registration requires verified Ophthalmic License & Health Facility (HFR) Authorization Code.");
        return;
      }
    }

    if (regRole === "patient") {
      if (!cleanAadhaar && !cleanPhone && !abhaId.trim()) {
        setError("Patients must enter at least a 12-digit Aadhaar Number or a 10-digit Mobile Number.");
        return;
      }
      if (cleanAadhaar && !aadhaarValid) {
        setError("Aadhaar Number must be 12 valid numeric digits (cannot start with 0 or 1 or use repeating digits).");
        return;
      }
      if (cleanPhone && !phoneValid) {
        setError("Mobile Number must be a valid 10-digit Indian number starting with 6, 7, 8, or 9.");
        return;
      }
    }

    setLoading(true);
    try {
      const payload = {
        name: registerName.trim(),
        email: registerEmail.trim(),
        password: registerPassword,
        role: regRole,
        // Doctor fields
        nmc_number: regRole === "doctor" ? nmcNumber.trim() : undefined,
        medical_council: regRole === "doctor" ? medicalCouncil : undefined,
        qualification: regRole === "doctor" ? qualification : undefined,
        specialization: regRole === "doctor" ? specialization : undefined,
        // Staff fields
        staff_license_id: regRole === "staff" ? staffLicenseId.trim() : undefined,
        hospital_facility_id: regRole === "staff" ? hospitalFacilityId.trim() : undefined,
        designation: regRole === "staff" ? staffDesignation : undefined,
        // Patient fields
        aadhaar_number: regRole === "patient" && cleanAadhaar ? cleanAadhaar : undefined,
        phone: regRole === "patient" && cleanPhone ? cleanPhone : undefined,
        abha_id: regRole === "patient" && abhaId.trim() ? abhaId.trim() : undefined,
        gender: regRole === "patient" ? gender : undefined,
        date_of_birth: regRole === "patient" && dateOfBirth ? dateOfBirth : undefined,
        diabetes_type: regRole === "patient" ? diabetesType : undefined
      };

      const res = await fetch(`${API_BASE}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Registration failed.");
      }

      if (data.access_token && data.user) {
        onLogin(data.access_token, data.user);
        return;
      }

      setSuccess("Account verified and created successfully! You may now sign in.");
      setEmail(registerEmail.trim());
      setPassword(registerPassword);
      setIsRegistering(false);
    } catch (err) {
      setError(formatFetchError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-screen-wrapper">
      <div className="clinical-portal-layout">
        {/* LEFT PANEL: INSTITUTIONAL TRUST & ELIGIBILITY SIDEBAR */}
        <div className="clinical-hero-panel">
          <div className="hero-top-content">
            <div className="hero-badge-pill">
              <ShieldCheck size={15} />
              <span>ABDM & NMC Compliant Clinical Gateway</span>
            </div>

            <div className="hero-brand-lockup">
              <div className="hero-brand-icon">
                <Eye size={30} />
              </div>
              <div>
                <h1>VisionX-DR</h1>
                <p>AI Retinal Screening & Tele-Ophthalmology Portal</p>
              </div>
            </div>

            <p className="hero-lead-text">
              An accredited clinical workspace connecting hospital retina specialists, certified ophthalmic screening officers, and diabetic patients through EfficientNet-B0 AI grading and Grad-CAM lesion explainability.
            </p>
          </div>

          {/* ROLE ELIGIBILITY GUIDELINES */}
          <div className="eligibility-guide-list">
            <div className="eligibility-item">
              <div className="elig-icon-box elig-doc">
                <Stethoscope size={18} />
              </div>
              <div>
                <h4>Ophthalmologists & Retina Specialists</h4>
                <p>
                  Verified strictly via <strong>NMC / State Medical Council Registration ID</strong> (auto-fetches medical council, qualification & hospital affiliation).
                </p>
              </div>
            </div>

            <div className="eligibility-item">
              <div className="elig-icon-box elig-staff">
                <ClipboardList size={18} />
              </div>
              <div>
                <h4>Authorized Screening Staffers</h4>
                <p>
                  Restricted to certified <strong>AHPC / COO / NOA Ophthalmic Officers</strong> linked with an accredited <strong>Health Facility Registry (HFR) Code</strong>.
                </p>
              </div>
            </div>

            <div className="eligibility-item">
              <div className="elig-icon-box elig-pat">
                <User size={18} />
              </div>
              <div>
                <h4>Registered Patients</h4>
                <p>
                  Secured with <strong>12-digit Aadhaar Number</strong> or <strong>10-digit Indian Mobile Number</strong> to access longitudinal fundus scans, prescriptions & reports.
                </p>
              </div>
            </div>
          </div>

          <div className="hero-trust-footer">
            <span className="trust-pill">EfficientNet-B0 AI</span>
            <span className="trust-pill">Grad-CAM XAI</span>
            <span className="trust-pill">TLS Encrypted DB</span>
          </div>
        </div>

        {/* RIGHT PANEL: AUTHENTICATION & VERIFIED REGISTRATION FORM */}
        <div className="login-form-card">
          <div className="auth-mode-toggle">
            <button
              type="button"
              className={`btn-auth-toggle ${!isRegistering ? "active" : ""}`}
              onClick={() => {
                setIsRegistering(false);
                setError("");
                setSuccess("");
              }}
            >
              Portal Sign In
            </button>
            <button
              type="button"
              className={`btn-auth-toggle ${isRegistering ? "active" : ""}`}
              onClick={() => {
                setIsRegistering(true);
                setError("");
                setSuccess("");
              }}
            >
              Verified Role Registration
            </button>
          </div>

          {error && (
            <div className="alert-box alert-error" style={{ display: "flex", alignItems: "flex-start", gap: "8px" }}>
              <AlertCircle size={17} style={{ flexShrink: 0, marginTop: "2px" }} />
              <span>{error}</span>
            </div>
          )}
          {success && (
            <div className="alert-box alert-success" style={{ display: "flex", alignItems: "flex-start", gap: "8px" }}>
              <CheckCircle2 size={17} style={{ flexShrink: 0, marginTop: "2px" }} />
              <span>{success}</span>
            </div>
          )}

          {!isRegistering ? (
            /* ================= SIGN IN FORM ================= */
            <form onSubmit={handleLoginSubmit} className="auth-form">
              <div className="form-header-sub">
                <h3>Sign In to Clinical Workspace</h3>
                <p>Enter your verified credentials to access your role dashboard.</p>
              </div>

              <div className="form-group">
                <label>Registered Email Address</label>
                <div className="input-with-icon">
                  <input
                    type="email"
                    placeholder="doctor@hospital.org or patient@mail.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                  <Mail size={16} className={email ? "icon-hidden" : ""} />
                </div>
              </div>

              <div className="form-group">
                <label>Password</label>
                <div className="input-with-icon input-with-right-toggle">
                  <input
                    type={showLoginPwd ? "text" : "password"}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                  <Lock size={16} className={password ? "icon-hidden" : ""} />
                  <button
                    type="button"
                    className="pwd-toggle-btn"
                    onClick={() => setShowLoginPwd(!showLoginPwd)}
                    title={showLoginPwd ? "Hide password" : "Show password"}
                  >
                    {showLoginPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                className="btn-primary-action btn-full"
                disabled={loading}
              >
                {loading ? "Authenticating..." : "Authenticate & Enter Portal"}
              </button>

              <div className="auth-switch-hint">
                <span>Need an accredited Doctor, Staff, or Patient account?</span>
                <button
                  type="button"
                  className="btn-inline-link"
                  onClick={() => {
                    setIsRegistering(true);
                    setError("");
                  }}
                >
                  Register with Credentials &rarr;
                </button>
              </div>
            </form>
          ) : (
            /* ================= MULTI-ROLE REGISTRATION FORM ================= */
            <form onSubmit={handleRegisterSubmit} className="auth-form reg-scroll-area">
              <div className="role-selector-header">
                <label>Select Account Role *</label>
                <div className="role-pill-tabs">
                  <button
                    type="button"
                    className={`role-tab-btn ${regRole === "patient" ? "active role-patient" : ""}`}
                    onClick={() => resetRoleVerification("patient")}
                  >
                    <User size={15} /> Patient
                  </button>
                  <button
                    type="button"
                    className={`role-tab-btn ${regRole === "doctor" ? "active role-doctor" : ""}`}
                    onClick={() => resetRoleVerification("doctor")}
                  >
                    <Stethoscope size={15} /> Doctor
                  </button>
                  <button
                    type="button"
                    className={`role-tab-btn ${regRole === "staff" ? "active role-staff" : ""}`}
                    onClick={() => resetRoleVerification("staff")}
                  >
                    <ClipboardList size={15} /> Staffer
                  </button>
                </div>
              </div>

              {/* ---------- ROLE 1: DOCTOR NMC VERIFICATION & AUTO-FILL ---------- */}
              {regRole === "doctor" && (
                <div className="constraint-verification-box box-doctor">
                  <div className="verify-box-title">
                    <Award size={16} />
                    <span>Indian Medical Council Verification (Required)</span>
                  </div>
                  <p className="verify-box-hint">
                    Enter your <strong>NMC or State Medical Council Registration Number</strong> to verify practice eligibility and auto-fill your credentials.
                  </p>

                  <div className="verify-input-row">
                    <input
                      type="text"
                      placeholder="e.g. DMC-67842, MCI-14-52319, MMC-2015/04/1298"
                      value={nmcNumber}
                      onChange={(e) => {
                        setNmcNumber(e.target.value);
                        setDoctorVerified(false);
                      }}
                      required
                    />
                    <button
                      type="button"
                      className="btn-verify-lookup"
                      onClick={() => handleVerifyDoctor()}
                      disabled={verifyingDoctor || !nmcNumber.trim()}
                    >
                      {verifyingDoctor ? "Checking..." : doctorVerified ? "Verified" : "Verify & Fetch"}
                    </button>
                  </div>

                  <div className="sample-registry-chips">
                    <span>Registry Samples:</span>
                    {["DMC-67842", "MCI-14-52319", "KMC-45892", "NMC-2022-88412"].map((code) => (
                      <button
                        key={code}
                        type="button"
                        className="sample-chip-btn"
                        onClick={() => handleVerifyDoctor(code)}
                      >
                        {code}
                      </button>
                    ))}
                  </div>

                  {doctorVerified && (
                    <div className="verified-autofill-card">
                      <div className="autofill-badge-top">
                        <CheckCircle2 size={15} />
                        <strong>{docVerifyMsg}</strong>
                      </div>
                      <div className="autofill-grid">
                        <div>
                          <span>Medical Council</span>
                          <strong>{medicalCouncil}</strong>
                        </div>
                        <div>
                          <span>Registration Year</span>
                          <strong>{docRegYear}</strong>
                        </div>
                        <div className="col-span-2">
                          <span>Verified Qualification</span>
                          <strong>{qualification}</strong>
                        </div>
                        <div className="col-span-2">
                          <span>Specialization & Hospital</span>
                          <strong>{specialization} ({docHospital})</strong>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* ---------- ROLE 2: SCREENING STAFF AHPC + FACILITY VERIFICATION ---------- */}
              {regRole === "staff" && (
                <div className="constraint-verification-box box-staff">
                  <div className="verify-box-title">
                    <FileCheck2 size={16} />
                    <span>Certified Ophthalmic Screener Verification (Restricted)</span>
                  </div>
                  <p className="verify-box-hint">
                    Restricted to credentialed allied eye-care staff. Both an <strong>AHPC / COO / NOA License</strong> and a <strong>Hospital Facility ID (HFR)</strong> are mandatory.
                  </p>

                  <div className="two-col-mini">
                    <div className="form-group">
                      <label>Staff License Code *</label>
                      <input
                        type="text"
                        placeholder="e.g. COO-MH-2022-841"
                        value={staffLicenseId}
                        onChange={(e) => {
                          setStaffLicenseId(e.target.value);
                          setStaffVerified(false);
                        }}
                        required
                      />
                    </div>
                    <div className="form-group">
                      <label>Facility Auth ID (HFR) *</label>
                      <input
                        type="text"
                        placeholder="e.g. IN-HFR-100234"
                        value={hospitalFacilityId}
                        onChange={(e) => {
                          setHospitalFacilityId(e.target.value);
                          setStaffVerified(false);
                        }}
                        required
                      />
                    </div>
                  </div>

                  <div className="staff-verify-actions">
                    <button
                      type="button"
                      className="btn-verify-lookup btn-staff-verify"
                      onClick={() => handleVerifyStaff()}
                      disabled={verifyingStaff || !staffLicenseId.trim()}
                    >
                      {verifyingStaff ? "Verifying License..." : staffVerified ? "Credentials Verified" : "Verify Staff Credentials"}
                    </button>
                  </div>

                  <div className="sample-registry-chips">
                    <span>Registry Samples:</span>
                    <button
                      type="button"
                      className="sample-chip-btn"
                      onClick={() => handleVerifyStaff("COO-MH-2022-841", "IN-HFR-100234")}
                    >
                      COO-MH-2022-841
                    </button>
                    <button
                      type="button"
                      className="sample-chip-btn"
                      onClick={() => handleVerifyStaff("NOA-DL-9412", "IN-HFR-100876")}
                    >
                      NOA-DL-9412
                    </button>
                    <button
                      type="button"
                      className="sample-chip-btn"
                      onClick={() => handleVerifyStaff("AHPC-KA-5521", "IN-HFR-100512")}
                    >
                      AHPC-KA-5521
                    </button>
                  </div>

                  {staffVerified && (
                    <div className="verified-autofill-card">
                      <div className="autofill-badge-top">
                        <CheckCircle2 size={15} />
                        <strong>{staffVerifyMsg}</strong>
                      </div>
                      <div className="autofill-grid">
                        <div>
                          <span>Designation</span>
                          <strong>{staffDesignation}</strong>
                        </div>
                        <div>
                          <span>HFR Facility ID</span>
                          <strong>{hospitalFacilityId}</strong>
                        </div>
                        <div className="col-span-2">
                          <span>Assigned Screening Unit</span>
                          <strong>{staffFacilityName}</strong>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* ---------- ROLE 3: PATIENT AADHAAR OR MOBILE CONSTRAINTS ---------- */}
              {regRole === "patient" && (
                <div className="constraint-verification-box box-patient">
                  <div className="verify-box-title">
                    <CreditCard size={16} />
                    <span>Patient Identity Check (Aadhaar or Mobile Required)</span>
                  </div>
                  <p className="verify-box-hint">
                    Provide a valid <strong>12-digit Aadhaar Number</strong> or <strong>10-digit Indian Mobile Number</strong> (at least one is required).
                  </p>

                  <div className="two-col-mini">
                    <div className="form-group">
                      <label>
                        Aadhaar Number (12 Digits)
                        {cleanAadhaar && (
                          <span className={`inline-status ${aadhaarValid ? "ok" : "bad"}`}>
                            {aadhaarValid ? " Valid" : " Invalid"}
                          </span>
                        )}
                      </label>
                      <input
                        type="text"
                        maxLength={14}
                        placeholder="e.g. 4532 8901 7654"
                        value={aadhaarNumber}
                        onChange={(e) => setAadhaarNumber(e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>
                        Mobile Number (+91)
                        {cleanPhone && (
                          <span className={`inline-status ${phoneValid ? "ok" : "bad"}`}>
                            {phoneValid ? " Valid" : " Invalid"}
                          </span>
                        )}
                      </label>
                      <input
                        type="tel"
                        maxLength={14}
                        placeholder="e.g. 9876543210"
                        value={phone}
                        onChange={(e) => setPhone(e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="two-col-mini" style={{ marginTop: "8px" }}>
                    <div className="form-group">
                      <label>Gender</label>
                      <select value={gender} onChange={(e) => setGender(e.target.value)}>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label>Diabetes Type</label>
                      <select value={diabetesType} onChange={(e) => setDiabetesType(e.target.value)}>
                        <option value="Type 2">Type 2 Diabetes</option>
                        <option value="Type 1">Type 1 Diabetes</option>
                        <option value="Gestational">Gestational Diabetes</option>
                        <option value="Pre-diabetic">Pre-diabetic / Annual Check</option>
                      </select>
                    </div>
                  </div>
                </div>
              )}

              {/* ---------- COMMON ACCOUNT DETAILS ---------- */}
              <div className="two-col-mini">
                <div className="form-group">
                  <label>Full Name *</label>
                  <input
                    type="text"
                    placeholder={regRole === "doctor" ? "Dr. Full Name (auto-filled if found)" : "Enter full legal name"}
                    value={registerName}
                    onChange={(e) => setRegisterName(e.target.value)}
                    required
                  />
                </div>
                <div className="form-group">
                  <label>Email Address *</label>
                  <input
                    type="email"
                    placeholder="you@domain.com"
                    value={registerEmail}
                    onChange={(e) => setRegisterEmail(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="two-col-mini">
                <div className="form-group">
                  <label>Password *</label>
                  <div className="input-with-right-toggle">
                    <input
                      type={showRegPwd ? "text" : "password"}
                      placeholder="Min 6 chars + number"
                      value={registerPassword}
                      onChange={(e) => setRegisterPassword(e.target.value)}
                      required
                    />
                    <button
                      type="button"
                      className="pwd-toggle-btn"
                      onClick={() => setShowRegPwd(!showRegPwd)}
                    >
                      {showRegPwd ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </div>
                <div className="form-group">
                  <label>Confirm Password *</label>
                  <input
                    type="password"
                    placeholder="Re-enter password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    required
                  />
                </div>
              </div>

              {/* PASSWORD CONSTRAINTS INDICATOR */}
              <div className="constraint-checklist">
                <span className={hasMinLen ? "met" : ""}>
                  {hasMinLen ? "✓" : "•"} Min 6 characters
                </span>
                <span className={hasLetterAndDigit ? "met" : ""}>
                  {hasLetterAndDigit ? "✓" : "•"} Letters & numbers
                </span>
                <span className={passwordsMatch ? "met" : ""}>
                  {passwordsMatch ? "✓" : "•"} Passwords match
                </span>
              </div>

              <button
                type="submit"
                className="btn-primary-action btn-full"
                disabled={
                  loading ||
                  (regRole === "doctor" && !doctorVerified) ||
                  (regRole === "staff" && !staffVerified)
                }
              >
                {loading
                  ? "Verifying & Provisioning Account..."
                  : regRole === "doctor"
                    ? "Complete Doctor Registration"
                    : regRole === "staff"
                      ? "Complete Staff Registration"
                      : "Register Patient Account"}
              </button>
            </form>
          )}

          <div className="auth-footer-note">
            <span>VisionX Clinical Tele-Ophthalmology • Role-Based Access Control (RBAC)</span>
          </div>
        </div>
      </div>
    </div>
  );
}
