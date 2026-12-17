import { PatientMobileShell } from "@/components/layout/PatientMobileShell";
import { Phase2PatientVisits } from "@/components/phase2/Phase2PatientVisits";

export default function PatientVisitsPage() {
  return (
    <PatientMobileShell activeTab="visits">
      <Phase2PatientVisits />
    </PatientMobileShell>
  );
}
