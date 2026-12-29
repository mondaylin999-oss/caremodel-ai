"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function QualityPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/quality`).then(setData).catch(() => undefined); }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader kicker="Profiling" title="Data quality analysis" description={data?.note} />
      <div className="grid gap-3 md:grid-cols-3">
        {(data?.datasets || []).map((dataset: any) => (
          <div key={dataset.id} className="metric-card">
            <div className="font-semibold">{dataset.name}</div>
            <div className="mt-1 text-sm text-[var(--muted)]">{dataset.row_count} rows · {dataset.column_count} columns</div>
            <div className="display mt-3 text-3xl font-semibold">{dataset.quality_score ?? "—"}</div>
          </div>
        ))}
      </div>
      <div className="table-wrap mt-5">
        <table className="w-full text-left text-sm">
          <thead><tr><th>Issue</th><th>Dataset</th><th>Severity</th><th>Suggestion</th></tr></thead>
          <tbody>
            {(data?.issues || []).map((issue: any) => (
              <tr key={issue.id} className="align-top">
                <td>{issue.description}</td>
                <td>{issue.dataset_name}</td>
                <td className="capitalize">{issue.severity}</td>
                <td>{issue.suggested_correction}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
