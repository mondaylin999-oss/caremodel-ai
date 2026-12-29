"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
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
      <h1 className="text-2xl font-semibold">Data model editor</h1>
      <p className="mt-1 text-sm text-slate-500">Inspect generated entities, keys, and evidence. Status: {model?.status || "not generated"}</p>
      <div className="mt-5 space-y-4">
        {entities.map((entity: any) => (
          <div key={entity.name} className="card p-4">
            <div className="font-medium">{entity.name}</div>
            <p className="text-sm text-slate-500">{entity.description}</p>
            <table className="mt-3 w-full text-left text-xs">
              <thead><tr><th>Attribute</th><th>Type</th><th>Keys</th><th>Evidence</th></tr></thead>
              <tbody>
                {entity.attributes.map((attr: any) => (
                  <tr key={attr.name} className="border-t">
                    <td className="py-1">{attr.name}</td>
                    <td>{attr.data_type}</td>
                    <td>{attr.is_primary_key ? "PK" : attr.is_foreign_key ? "FK" : ""}</td>
                    <td>{(attr.source_evidence || []).join("; ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
