"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function ModelPage() {
  const { id } = useParams<{ id: string }>();
  const [model, setModel] = useState<any>(null);
  useEffect(() => {
    api<any[]>(`/api/projects/${id}/models`).then(async (models) => {
      if (models[0]) setModel(await api(`/api/models/${models[0].id}`));
    }).catch(() => undefined);
  }, [id]);
  const entities = model?.model_json?.entities || [];
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader
        kicker="Schema"
        title="Data model editor"
        description={`Inspect generated entities, keys, and evidence. Status: ${model?.status || "not generated"}`}
      />
      <div className="space-y-4">
        {entities.map((entity: any) => (
          <div key={entity.name} className="card overflow-hidden">
            <div className="border-b border-[var(--line)] bg-[#f7f1e6] px-5 py-4">
              <div className="font-semibold">{entity.name}</div>
              <p className="text-sm text-[var(--muted)]">{entity.description}</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead><tr><th>Attribute</th><th>Type</th><th>Keys</th><th>Evidence</th></tr></thead>
                <tbody>
                  {entity.attributes.map((attr: any) => (
                    <tr key={attr.name}>
                      <td className="font-medium">{attr.name}</td>
                      <td>{attr.data_type}</td>
                      <td>{attr.is_primary_key ? "PK" : attr.is_foreign_key ? "FK" : ""}</td>
                      <td>{(attr.source_evidence || []).join("; ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
