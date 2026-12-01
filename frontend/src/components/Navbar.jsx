import React from "react";
import { Eye, LogOut, User, Shield, Stethoscope, ClipboardList, BadgeCheck } from "lucide-react";

export default function Navbar({ user, onLogout }) {
  const roleBadges = {
    admin: { label: "System Administrator", color: "badge-admin", icon: Shield },
    doctor: { label: "Retina Specialist / Ophthalmologist", color: "badge-doctor", icon: Stethoscope },
    staff: { label: "Certified Screening Officer", color: "badge-staff", icon: ClipboardList },
    patient: { label: "Patient Health Portal", color: "badge-patient", icon: User },
  };

  const currentRoleConfig = roleBadges[user?.role] || roleBadges.patient;
  const RoleIcon = currentRoleConfig.icon;

  const credentialLabel =
    user?.nmc_number
      ? `NMC: ${user.nmc_number}`
      : user?.staff_license_id
        ? `AHPC: ${user.staff_license_id}`
        : user?.patient?.patient_id
          ? `ID: ${user.patient.patient_id}`
          : null;

  return (
    <header className="site-header">
      <div className="header-inner">
        {/* BRAND */}
        <div className="brand-group">
          <div className="brand-logo-icon">
            <Eye size={22} className="logo-svg" />
          </div>
          <div className="brand-titles">
            <span className="brand-name">VisionX-DR</span>
            <span className="brand-tagline">National Tele-Ophthalmology & Diabetic Retinopathy Screening</span>
          </div>
        </div>

        {/* ACTIVE USER BAR */}
        <div className="header-user-controls">
          {credentialLabel && (
            <div className="navbar-cred-chip" title="Verified Healthcare Registry Identifier">
              <BadgeCheck size={14} />
              <span>{credentialLabel}</span>
            </div>
          )}

          {/* ACTIVE USER BADGE */}
          <div className="user-profile-badge">
            <div className="user-avatar-circle">
              {user?.name ? user.name.charAt(0).toUpperCase() : "U"}
            </div>
            <div className="user-text-info">
              <span className="user-display-name">{user?.name}</span>
              <span className={`role-pill ${currentRoleConfig.color}`}>
                <RoleIcon size={12} /> {currentRoleConfig.label}
              </span>
            </div>
          </div>

          {/* LOGOUT */}
          <button
            type="button"
            className="btn-logout"
            onClick={onLogout}
            title="Sign out of VisionX Portal"
          >
            <LogOut size={16} />
            <span>Sign Out</span>
          </button>
        </div>
      </div>
    </header>
  );
}
