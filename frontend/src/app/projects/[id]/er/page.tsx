"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { ERDiagram } from "@/components/ERDiagram";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function ERPage() {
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
      <PageHeader kicker="Diagram" title="ER diagram viewer" description="Inspect entities and relationships generated from the structured model." />
      {model ? (
        <ERDiagram entities={model.model_json?.entities || []} relationships={model.model_json?.relationships || []} />
      ) : (
        <p className="text-sm text-[var(--muted)]">Generate a model by running the workflow.</p>
      )}
    </AppShell>
  );
}
