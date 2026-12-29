"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function DatasetsPage() {
  const { id } = useParams<{ id: string }>();
  const [datasets, setDatasets] = useState<any[]>([]);
  const [preview, setPreview] = useState<any>(null);

  useEffect(() => {
    api<any[]>(`/api/projects/${id}/datasets`).then(setDatasets).catch(() => undefined);
  }, [id]);

  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader
        kicker="Tabular data"
        title="Dataset explorer"
        description="Datasets appear after a workflow profiles uploaded tabular files."
      />
      <div className="grid gap-3 md:grid-cols-2">
        {datasets.map((dataset) => (
          <button key={dataset.id} className="card p-5 text-left hover:bg-[#f7f1e6]" onClick={() => api(`/api/datasets/${dataset.id}/preview`).then(setPreview)}>
            <div className="font-semibold">{dataset.name}</div>
            <div className="mt-1 text-sm text-[var(--muted)]">{dataset.row_count} rows · {dataset.column_count} columns · score {dataset.quality_score ?? "—"}</div>
          </button>
        ))}
      </div>
      {preview && (
        <div className="table-wrap mt-5 p-0">
          <div className="px-5 py-4">
            <h2 className="font-semibold">{preview.name}</h2>
            <p className="text-xs text-[var(--muted)]">{preview.note}</p>
          </div>
          <table className="min-w-full text-left text-xs">
            <thead><tr>{preview.columns.map((col: string) => <th key={col}>{col}</th>)}</tr></thead>
            <tbody>
              {preview.rows.map((row: any, idx: number) => (
                <tr key={idx}>{preview.columns.map((col: string) => <td key={col}>{row[col]}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
