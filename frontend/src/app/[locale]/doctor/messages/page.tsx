import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorMessagesPage() {
  return (
    <DoctorWorkspaceShell activeSection="messages">
      <FutureModuleNotice
        moduleTitle="Secure Messaging & Availability Windows"
        targetPhase="Phase 6"
      />
    </DoctorWorkspaceShell>
  );
}
