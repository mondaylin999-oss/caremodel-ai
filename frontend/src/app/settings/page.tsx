"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, unknown> | null>(null);
  useEffect(() => {
    api<Record<string, unknown>>("/api/settings").then(setSettings).catch(() => undefined);
  }, []);
  const rows = [
    ["LLM provider", String(settings?.llm_provider ?? "demo")],
    ["Live LLM configured", String(settings?.live_llm_configured ?? false)],
    ["Upload limit", `${String(settings?.max_upload_mb ?? 20)} MB`],
    ["Retention", `${String(settings?.data_retention_days ?? 90)} days`],
  ];
  return (
    <AppShell>
      <PageHeader
        kicker="Workspace"
        title="Settings"
        description="Demo mode stays labeled when a live LLM is not configured."
      />
      <div className="card divide-y divide-[var(--line)] overflow-hidden">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-center justify-between gap-4 px-5 py-4 text-sm">
            <span className="text-[var(--muted)]">{label}</span>
            <span className="font-semibold">{value}</span>
          </div>
        ))}
      </div>
      <div className="card mt-4 space-y-3 p-5 text-sm leading-6 text-[var(--muted)]">
        <p>{String(settings?.disclaimer ?? "")}</p>
        <p>{String(settings?.privacy_note ?? "")}</p>
      </div>
    </AppShell>
  );
}
