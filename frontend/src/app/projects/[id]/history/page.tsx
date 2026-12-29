"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

export default function HistoryPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/history`).then(setData).catch(() => undefined); }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader kicker="Audit" title="Project history" description="Workflow executions and audit events for this workspace." />
      <div className="card p-5">
        <h2 className="text-lg font-semibold">Workflow executions</h2>
        <div className="mt-4 space-y-2">
          {(data?.workflows || []).map((wf: any) => (
            <div key={wf.id} className="flex items-center justify-between rounded-2xl bg-[#f7f1e6] px-4 py-3 text-sm">
              <span>{wf.id.slice(0, 8)} · {wf.current_step}</span>
              <StatusBadge status={wf.status} />
            </div>
          ))}
        </div>
      </div>
      <div className="card mt-4 p-5">
        <h2 className="text-lg font-semibold">Audit log</h2>
        <ul className="mt-4 space-y-2 text-sm">
          {(data?.audit_logs || []).map((log: any) => (
            <li key={log.id} className="rounded-2xl border border-[var(--line)] px-4 py-3">{log.action} · {log.resource_type}</li>
          ))}
        </ul>
      </div>
    </AppShell>
  );
}
