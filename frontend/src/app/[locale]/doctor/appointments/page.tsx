import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorAppointmentsPage() {
  return (
    <DoctorWorkspaceShell activeSection="appointments">
      <FutureModuleNotice
        moduleTitle="Appointments & Live OPD Queue"
        targetPhase="Phase 2"
      />
    </DoctorWorkspaceShell>
  );
}
