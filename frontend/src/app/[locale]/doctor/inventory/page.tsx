import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorInventoryPage() {
  return (
    <DoctorWorkspaceShell activeSection="inventory">
      <FutureModuleNotice
        moduleTitle="Pharmacy Inventory — Batches, Expiry Alerts & FEFO Dispensing"
        targetPhase="Phase 5 (Feature-Flagged)"
      />
    </DoctorWorkspaceShell>
  );
}
