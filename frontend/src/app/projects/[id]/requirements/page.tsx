"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function RequirementsPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/requirements`).then(setData).catch(() => undefined); }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">Requirements analysis</h1>
      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <h2 className="font-medium">Extracted requirements</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {(data?.requirements || []).map((req: any) => (
              <li key={req.id} className="rounded-lg bg-slate-50 p-3">
                <div>{req.text}</div>
                <div className="mt-1 text-xs text-slate-500">{req.source} · confidence {req.confidence}{req.is_assumption ? " · assumption" : ""}</div>
              </li>
            ))}
          </ul>
        </div>
        <div className="space-y-4">
          <div className="card p-4">
            <h2 className="font-medium">Entities</h2>
            <div className="mt-2 flex flex-wrap gap-2">{(data?.entities || []).map((e: any) => <span key={e.id} className="badge bg-teal-50 text-teal-800">{e.name}</span>)}</div>
          </div>
          <div className="card p-4">
            <h2 className="font-medium">Relationships</h2>
            <ul className="mt-2 space-y-2 text-sm">
              {(data?.relationships || []).map((r: any) => (
                <li key={r.id}>{r.from_entity} → {r.to_entity} ({r.cardinality}){r.uncertain ? " · uncertain" : ""}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
