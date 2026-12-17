import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorSettingsPage() {
  return (
    <DoctorWorkspaceShell activeSection="settings">
      <FutureModuleNotice
        moduleTitle="Clinic Settings, Schedules, Feature Flags & Audit Viewer"
        targetPhase="Phases 2 & 5"
      />
    </DoctorWorkspaceShell>
  );
}
