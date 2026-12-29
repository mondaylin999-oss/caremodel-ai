"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function ValidationPage() {
  const { id } = useParams<{ id: string }>();
  const [validation, setValidation] = useState<any>(null);
  useEffect(() => {
    api<any[]>(`/api/projects/${id}/models`).then(async (models) => {
      if (models[0]) setValidation(await api(`/api/models/${models[0].id}/validation`));
    }).catch(() => undefined);
  }, [id]);
  const checks = validation?.summary?.checks || [];
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">Validation center</h1>
      <p className="mt-1 text-sm text-slate-500">Results come from deterministic checks and isolated SQL execution.</p>
      <div className="card mt-4 p-4">Overall result: {validation?.passed == null ? "Not run" : validation.passed ? "Passed" : "Failed"}</div>
      <div className="card mt-4 overflow-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50"><tr><th className="px-4 py-2">Check</th><th>Result</th><th>Details</th></tr></thead>
          <tbody>
            {checks.map((check: any) => (
              <tr key={check.check_name} className="border-t">
                <td className="px-4 py-2">{check.check_name}</td>
                <td>{check.passed ? "Passed" : "Failed"}</td>
                <td>{check.details}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
