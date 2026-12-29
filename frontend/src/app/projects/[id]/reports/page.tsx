"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { api } from "@/lib/api";

export default function ReportsPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<any>(null);
  useEffect(() => { api(`/api/projects/${id}/report`).then(setReport).catch(() => undefined); }, [id]);
  const content = report?.content;
  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">Generated reports</h1>
      {!content ? (
        <p className="mt-3 text-sm text-slate-500">{report?.note || "No report yet."}</p>
      ) : (
        <div className="mt-4 space-y-4">
          <div className="card p-4 text-sm">{content.disclaimer}</div>
          <div className="card p-4">
            <h2 className="font-medium">Verified results</h2>
            <p className="mt-2 text-sm">Validation passed: {String(content.verified_results?.validation?.passed)}</p>
            <ul className="mt-3 space-y-2 text-sm">
              {(content.verified_results?.dataset_profiles || []).map((profile: any) => (
                <li key={profile.dataset_name}>{profile.dataset_name}: {profile.row_count} rows, quality {profile.quality_score}, {profile.issue_count} issues</li>
              ))}
            </ul>
            <ul className="mt-3 space-y-1 text-sm text-slate-600">
              {(content.verified_results?.validation?.checks || []).map((check: any) => (
                <li key={check.check_name}>{check.passed ? "Passed" : "Failed"} · {check.check_name}: {check.details}</li>
              ))}
            </ul>
          </div>
          <div className="card p-4">
            <h2 className="font-medium">AI or demo suggestions</h2>
            <p className="mt-2 text-sm text-slate-600">{content.ai_or_demo_suggestions?.mode_label}</p>
            <ul className="mt-3 list-disc pl-5 text-sm">
              {(content.ai_or_demo_suggestions?.assumptions || []).map((item: string, idx: number) => <li key={idx}>{item}</li>)}
            </ul>
          </div>
          <div className="card p-4">
            <h2 className="font-medium">Human-approved decisions</h2>
            <ul className="mt-3 space-y-1 text-sm">
              {Object.entries(content.human_approved_decisions || {}).map(([key, value]) => (
                <li key={key}>{key}: {String(value)}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </AppShell>
  );
}
