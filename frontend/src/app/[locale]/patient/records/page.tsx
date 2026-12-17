import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";
import { PatientMobileShell } from "@/components/layout/PatientMobileShell";

export default function PatientRecordsPage() {
  return (
    <PatientMobileShell activeTab="records">
      <FutureModuleNotice
        moduleTitle="Records — Consultation Summaries, Prescriptions & Lab Reports"
        targetPhase="Phases 3 & 4"
      />
    </PatientMobileShell>
  );
}
