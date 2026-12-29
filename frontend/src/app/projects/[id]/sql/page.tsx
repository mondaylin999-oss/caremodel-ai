"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function SqlPage() {
  const { id } = useParams<{ id: string }>();
  const [model, setModel] = useState<any>(null);
  useEffect(() => {
    api<any[]>(`/api/projects/${id}/models`).then(async (models) => {
      if (models[0]) setModel(await api(`/api/models/${models[0].id}`));
    }).catch(() => undefined);
  }, [id]);
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">SQL schema viewer</h1>
      <p className="mt-1 text-sm text-slate-500">Preview only. Generated SQL is executed only in an isolated validation database.</p>
      <pre className="card mt-4 overflow-auto p-4 text-xs">{model?.sql || "No schema generated yet."}</pre>
      <h2 className="mt-6 font-medium">Alembic migration preview</h2>
      <pre className="card mt-2 overflow-auto p-4 text-xs">{model?.alembic_script || "No migration generated yet."}</pre>
    </AppShell>
  );
}
