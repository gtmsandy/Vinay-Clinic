import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { Phase2DoctorDashboard } from "@/components/phase2/Phase2DoctorDashboard";

export default function DoctorDashboardPage() {
  return (
    <DoctorWorkspaceShell activeSection="dashboard">
      <Phase2DoctorDashboard />
    </DoctorWorkspaceShell>
  );
}
