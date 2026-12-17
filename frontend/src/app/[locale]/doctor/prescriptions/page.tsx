import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorPrescriptionsPage() {
  return (
    <DoctorWorkspaceShell activeSection="prescriptions">
      <FutureModuleNotice
        moduleTitle="Prescriptions — Structured Rx Builder, Pathya-Apathya & A4 PDF"
        targetPhase="Phase 3"
      />
    </DoctorWorkspaceShell>
  );
}
