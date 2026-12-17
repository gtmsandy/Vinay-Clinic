import { DoctorWorkspaceShell } from "@/components/layout/DoctorWorkspaceShell";
import { FutureModuleNotice } from "@/components/layout/FutureModuleNotice";

export default function DoctorBillingPage() {
  return (
    <DoctorWorkspaceShell activeSection="billing">
      <FutureModuleNotice
        moduleTitle="Billing — NPR Invoices, Receipts & Refunds"
        targetPhase="Phase 5"
      />
    </DoctorWorkspaceShell>
  );
}
