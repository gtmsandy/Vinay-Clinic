export interface PublicClinicInfo {
  clinic_id: string;
  name: string;
  timezone: string;
  currency: string;
  emergency_notice_en: string;
  emergency_notice_ne: string;
  operating_hours_summary: Record<string, unknown>;
  feature_flags: Record<string, boolean>;
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

export async function fetchBackendHealth(): Promise<{ status: string } | null> {
  try {
    const res = await fetch(`${API_BASE}/health/live`, { cache: "no-store" });
    if (!res.ok) return null;
    return (await res.json()) as { status: string };
  } catch {
    return null;
  }
}

export async function fetchPublicClinicInfo(): Promise<PublicClinicInfo | null> {
  try {
    const res = await fetch(`${API_BASE}/public/clinic`, { cache: "no-store" });
    if (!res.ok) return null;
    return (await res.json()) as PublicClinicInfo;
  } catch {
    return null;
  }
}
