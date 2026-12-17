"use client";

import * as React from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
function csrfToken() { return document.cookie.split("; ").find((part) => part.startsWith("vinay_csrf="))?.split("=", 2)[1] ?? ""; }

export function AuthLoginCard({ mode, title, subtitle }: { mode: "patient" | "doctor"; title: string; subtitle: string }) {
  const [registering, setRegistering] = React.useState(false);
  const [identifier, setIdentifier] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [fullName, setFullName] = React.useState("");
  const [mfaCode, setMfaCode] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError(null);
    const path = registering ? "/auth/patient/register" : "/auth/login";
    const body = registering ? { phone: identifier, password, full_name: fullName } : { identifier, password, ...(mode === "doctor" ? { mfa_code: mfaCode || undefined } : {}) };
    try {
      const result = await fetch(`${API_BASE}${path}`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!result.ok) throw new Error((await result.json()).error?.message ?? "Authentication failed.");
      window.location.assign(mode === "doctor" ? "/en/doctor/dashboard" : "/en/patient/home");
    } catch (err) { setError(err instanceof Error ? err.message : "Authentication failed."); } finally { setBusy(false); }
  }

  return <Card className="mx-auto max-w-lg"><CardHeader><CardTitle>{title}</CardTitle><p className="text-sm text-muted">{subtitle}</p></CardHeader><CardContent><form onSubmit={submit} className="space-y-4" noValidate>
    {registering && <Input aria-label="Full name" placeholder="Full name" value={fullName} onChange={(e) => setFullName(e.target.value)} required />}
    <Input aria-label={mode === "patient" ? "Nepal phone number" : "Username or email"} placeholder={mode === "patient" ? "+977 9841234567" : "Username or email"} value={identifier} onChange={(e) => setIdentifier(e.target.value)} required />
    <Input aria-label="Password" placeholder="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
    {mode === "doctor" && !registering && <Input aria-label="MFA code" placeholder="6-digit MFA code" inputMode="numeric" value={mfaCode} onChange={(e) => setMfaCode(e.target.value)} />}
    {error && <Alert variant="danger" title="Authentication error">{error}</Alert>}
    <Button type="submit" disabled={busy}>{busy ? "Please wait…" : registering ? "Register" : "Sign in"}</Button>
    {mode === "patient" && <button type="button" className="text-sm underline" onClick={() => setRegistering((value) => !value)}>{registering ? "Already registered? Sign in" : "Create patient account"}</button>}
  </form></CardContent></Card>;
}
