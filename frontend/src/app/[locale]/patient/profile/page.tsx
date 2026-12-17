import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";
import { PatientMobileShell } from "@/components/layout/PatientMobileShell";

export default function PatientProfilePage() {
  return (
    <PatientMobileShell activeTab="profile">
      <FutureModuleNotice
        moduleTitle="Profile — Family Profiles, Consents & Notification Preferences"
        targetPhase="Phase 4"
      />
    </PatientMobileShell>
  );
}
