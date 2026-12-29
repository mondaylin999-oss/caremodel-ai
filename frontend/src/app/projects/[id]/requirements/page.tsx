"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function RequirementsPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/requirements`).then(setData).catch(() => undefined); }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader kicker="Analysis" title="Requirements analysis" description="Extracted requirements, entities, and relationships from the CareBridge materials." />
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="text-lg font-semibold">Extracted requirements</h2>
          <ul className="mt-4 space-y-2 text-sm">
            {(data?.requirements || []).map((req: any) => (
              <li key={req.id} className="rounded-2xl bg-[#f7f1e6] p-3">
                <div>{req.text}</div>
                <div className="mt-1 text-xs text-[var(--muted)]">{req.source} · confidence {req.confidence}{req.is_assumption ? " · assumption" : ""}</div>
              </li>
            ))}
          </ul>
        </div>
        <div className="space-y-4">
          <div className="card p-5">
            <h2 className="text-lg font-semibold">Entities</h2>
            <div className="mt-3 flex flex-wrap gap-2">{(data?.entities || []).map((e: any) => <span key={e.id} className="badge bg-[#e5f3ee] text-[#1b6b5a]">{e.name}</span>)}</div>
          </div>
          <div className="card p-5">
            <h2 className="text-lg font-semibold">Relationships</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {(data?.relationships || []).map((r: any) => (
                <li key={r.id} className="rounded-2xl border border-[var(--line)] px-3 py-2">{r.from_entity} → {r.to_entity} ({r.cardinality}){r.uncertain ? " · uncertain" : ""}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
