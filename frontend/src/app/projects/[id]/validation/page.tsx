"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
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
      <PageHeader
        kicker="Checks"
        title="Validation center"
        description="Results come from deterministic checks and isolated SQL execution."
      />
      <div className="metric-card">
        Overall result: {validation?.passed == null ? "Not run" : validation.passed ? "Passed" : "Failed"}
      </div>
      <div className="table-wrap mt-4">
        <table className="w-full text-left text-sm">
          <thead><tr><th>Check</th><th>Result</th><th>Details</th></tr></thead>
          <tbody>
            {checks.map((check: any) => (
              <tr key={check.check_name}>
                <td>{check.check_name}</td>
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
