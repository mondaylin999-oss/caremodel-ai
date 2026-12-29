"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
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
      <h1 className="text-2xl font-semibold">Dataset explorer</h1>
      <p className="mt-1 text-sm text-slate-500">Datasets appear after a workflow profiles uploaded tabular files.</p>
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {datasets.map((dataset) => (
          <button key={dataset.id} className="card p-4 text-left" onClick={() => api(`/api/datasets/${dataset.id}/preview`).then(setPreview)}>
            <div className="font-medium">{dataset.name}</div>
            <div className="text-sm text-slate-500">{dataset.row_count} rows · {dataset.column_count} columns · score {dataset.quality_score ?? "—"}</div>
          </button>
        ))}
      </div>
      {preview && (
        <div className="card mt-5 overflow-auto p-4">
          <h2 className="font-medium">{preview.name}</h2>
          <p className="text-xs text-slate-500">{preview.note}</p>
          <table className="mt-3 min-w-full text-left text-xs">
            <thead><tr>{preview.columns.map((col: string) => <th key={col} className="px-2 py-1">{col}</th>)}</tr></thead>
            <tbody>
              {preview.rows.map((row: any, idx: number) => (
                <tr key={idx} className="border-t">{preview.columns.map((col: string) => <td key={col} className="px-2 py-1">{row[col]}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
