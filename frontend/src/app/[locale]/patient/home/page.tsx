import { EmergencyBanner } from "@/components/layout/EmergencyBanner";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";
import { PatientMobileShell } from "@/components/layout/PatientMobileShell";

export default function PatientHomePage() {
  return (
    <PatientMobileShell activeTab="home">
      <EmergencyBanner />
      <FutureModuleNotice
        moduleTitle="Patient Home — Next Visit, Live Token & Medicine Timetable"
        targetPhase="Phases 2 & 4"
      />
    </PatientMobileShell>
  );
}
