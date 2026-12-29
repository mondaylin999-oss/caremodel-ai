"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, unknown> | null>(null);
  useEffect(() => {
    api<Record<string, unknown>>("/api/settings").then(setSettings).catch(() => undefined);
  }, []);
  return (
    <AppShell>
      <h1 className="text-2xl font-semibold">Settings</h1>
      <div className="card mt-5 space-y-3 p-5 text-sm">
        <div>LLM provider: {String(settings?.llm_provider ?? "demo")}</div>
        <div>Live LLM configured: {String(settings?.live_llm_configured ?? false)}</div>
        <div>Upload limit: {String(settings?.max_upload_mb ?? 20)} MB</div>
        <div>Retention: {String(settings?.data_retention_days ?? 90)} days</div>
        <p className="text-slate-600">{String(settings?.disclaimer ?? "")}</p>
        <p className="text-slate-600">{String(settings?.privacy_note ?? "")}</p>
      </div>
    </AppShell>
  );
}
