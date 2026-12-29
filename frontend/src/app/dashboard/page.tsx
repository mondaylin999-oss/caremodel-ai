"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

type Dashboard = {
  total_projects: number;
  active_projects: number;
  completed_workflows: number;
  pending_reviews: number;
  generated_models: number;
  validation_success_rate: number | null;
  recent_projects: { id: string; name: string; status: string; is_demo: boolean }[];
  recent_agent_activity: { agent_name: string; status: string }[];
  data_quality_overview: { dataset_count: number; average_quality_score: number | null };
  demo_mode: boolean;
};

export default function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Dashboard>("/api/dashboard").then(setData).catch((err) => setError(err.message));
  }, []);

  const cards = data
    ? [
        ["Total projects", data.total_projects],
        ["Active projects", data.active_projects],
        ["Completed workflows", data.completed_workflows],
        ["Pending reviews", data.pending_reviews],
        ["Generated models", data.generated_models],
        ["Validation success", data.validation_success_rate == null ? "—" : `${data.validation_success_rate}%`],
      ]
    : [];

  return (
    <AppShell>
      <PageHeader
        kicker="Overview"
        title="Dashboard"
        description="Figures are loaded from stored project data."
      />
      {error && <p className="mt-4 text-sm text-rose-700">{error}</p>}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map(([label, value]) => (
          <div key={String(label)} className="metric-card">
            <div className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">{label}</div>
            <div className="display mt-3 text-3xl font-semibold">{value}</div>
          </div>
        ))}
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="text-lg font-semibold">Recent projects</h2>
          <div className="mt-4 space-y-2">
            {data?.recent_projects.map((project) => (
              <Link key={project.id} href={`/projects/${project.id}`} className="flex items-center justify-between rounded-2xl border border-[var(--line)] px-4 py-3 hover:bg-[#f7f1e6]">
                <span className="font-medium">{project.name}{project.is_demo ? " · demo" : ""}</span>
                <StatusBadge status={project.status} />
              </Link>
            ))}
          </div>
        </div>
        <div className="card p-5">
          <h2 className="text-lg font-semibold">Recent agent activity</h2>
          <div className="mt-4 space-y-3 text-sm">
            {data?.recent_agent_activity.length ? data.recent_agent_activity.map((item, idx) => (
              <div key={idx} className="flex items-center justify-between rounded-2xl bg-[#f7f1e6] px-4 py-3">
                <span className="capitalize">{item.agent_name.replaceAll("_", " ")}</span>
                <StatusBadge status={item.status} />
              </div>
            )) : <p className="text-[var(--muted)]">No agent runs yet. Start a workflow from a project.</p>}
          </div>
          <div className="mt-4 text-sm text-[var(--muted)]">
            Datasets profiled: {data?.data_quality_overview.dataset_count ?? 0}
            {data?.data_quality_overview.average_quality_score != null && (
              <> · Average quality score {data.data_quality_overview.average_quality_score}</>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
