import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorPatientsPage() {
  return (
    <DoctorWorkspaceShell activeSection="patients">
      <FutureModuleNotice
        moduleTitle="Patient Search, Walk-In Registration & Duplicate Review"
        targetPhase="Phase 2"
      />
    </DoctorWorkspaceShell>
  );
}
