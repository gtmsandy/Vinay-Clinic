"use client";

import * as React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

const API = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
type QueueEntry = { id: string; token_label: string; state: string };

export function Phase2DoctorDashboard() {
  const [queue, setQueue] = React.useState<QueueEntry[]>([]);
  const [error, setError] = React.useState<string | null>(null);
  async function load() {
    const response = await fetch(`${API}/queue/today`, { credentials: "include", cache: "no-store" });
    if (!response.ok) { setError("Sign in with a doctor account to view today’s queue."); return; }
    setQueue((await response.json()) as QueueEntry[]);
  }
  React.useEffect(() => { const timer = window.setTimeout(() => void load(), 0); return () => window.clearTimeout(timer); }, []);
  async function act(id: string, action: string) {
    const csrf = document.cookie.split("; ").find((part) => part.startsWith("vinay_csrf="))?.split("=", 2)[1] ?? "";
    const response = await fetch(`${API}/queue/${id}/${action}`, { method: "POST", credentials: "include", headers: { "X-CSRF-Token": csrf } });
    if (response.ok) void load();
  }
  return <div className="space-y-6"><div><p className="text-sm font-semibold uppercase tracking-wide text-accent">Phase 2</p><h1 className="text-2xl font-bold text-foreground">Today&apos;s OPD operations</h1></div>{error && <p className="rounded-lg border border-border bg-surface p-4 text-muted">{error}</p>}<Card><CardHeader><CardTitle>Live queue</CardTitle></CardHeader><CardContent className="space-y-3">{!error && queue.length === 0 && <p className="text-muted">No patients are checked in today.</p>}{queue.map((entry) => <div key={entry.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3"><div><strong className="text-lg text-primary">{entry.token_label}</strong><span className="ml-3 text-sm text-muted">{entry.state}</span></div><div className="flex gap-2">{entry.state === "WAITING" && <Button size="sm" onClick={() => void act(entry.id, "call")}>Call</Button>}{entry.state === "CALLED" && <Button size="sm" onClick={() => void act(entry.id, "start")}>Start</Button>}{entry.state === "IN_CONSULTATION" && <Button size="sm" onClick={() => void act(entry.id, "complete")}>Complete</Button>}</div></div>)}</CardContent></Card></div>;
}
