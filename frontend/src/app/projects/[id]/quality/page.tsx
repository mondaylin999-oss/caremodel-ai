"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function QualityPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/quality`).then(setData).catch(() => undefined); }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">Data quality analysis</h1>
      <p className="mt-1 text-sm text-slate-500">{data?.note}</p>
      <div className="mt-4 grid gap-3 md:grid-cols-3">
        {(data?.datasets || []).map((dataset: any) => (
          <div key={dataset.id} className="card p-4">
            <div className="font-medium">{dataset.name}</div>
            <div className="text-sm text-slate-500">{dataset.row_count} rows · {dataset.column_count} columns</div>
            <div className="mt-2 text-xl font-semibold">{dataset.quality_score ?? "—"}</div>
          </div>
        ))}
      </div>
      <div className="card mt-5 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-slate-500"><tr><th className="px-4 py-2">Issue</th><th>Dataset</th><th>Severity</th><th>Suggestion</th></tr></thead>
          <tbody>
            {(data?.issues || []).map((issue: any) => (
              <tr key={issue.id} className="border-t align-top">
                <td className="px-4 py-2">{issue.description}</td>
                <td>{issue.dataset_name}</td>
                <td>{issue.severity}</td>
                <td>{issue.suggested_correction}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
