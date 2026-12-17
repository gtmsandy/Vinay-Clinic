import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorConsultationsPage() {
  return (
    <DoctorWorkspaceShell activeSection="consultations">
      <FutureModuleNotice
        moduleTitle="Consultations — EMR, Ayurvedic Assessments & Private Notes"
        targetPhase="Phase 3"
      />
    </DoctorWorkspaceShell>
  );
}
