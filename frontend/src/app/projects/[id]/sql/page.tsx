"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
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
      <PageHeader
        kicker="Export"
        title="SQL schema viewer"
        description="Preview only. Generated SQL is executed only in an isolated validation database."
      />
      <pre className="code-block mt-1">{model?.sql || "No schema generated yet."}</pre>
      <h2 className="mt-6 text-lg font-semibold">Alembic migration preview</h2>
      <pre className="code-block mt-3">{model?.alembic_script || "No migration generated yet."}</pre>
    </AppShell>
  );
}
