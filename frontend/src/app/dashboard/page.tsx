"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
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
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <p className="mt-1 text-sm text-slate-500">Figures are loaded from stored project data.</p>
      {error && <p className="mt-4 text-sm text-rose-700">{error}</p>}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map(([label, value]) => (
          <div key={String(label)} className="card p-4">
            <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
            <div className="mt-2 text-2xl font-semibold">{value}</div>
          </div>
        ))}
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <h2 className="font-medium">Recent projects</h2>
          <div className="mt-3 space-y-2">
            {data?.recent_projects.map((project) => (
              <Link key={project.id} href={`/projects/${project.id}`} className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 hover:bg-slate-50">
                <span>{project.name}{project.is_demo ? " · demo" : ""}</span>
                <StatusBadge status={project.status} />
              </Link>
            ))}
          </div>
        </div>
        <div className="card p-4">
          <h2 className="font-medium">Recent agent activity</h2>
          <div className="mt-3 space-y-2 text-sm">
            {data?.recent_agent_activity.length ? data.recent_agent_activity.map((item, idx) => (
              <div key={idx} className="flex items-center justify-between">
                <span>{item.agent_name}</span>
                <StatusBadge status={item.status} />
              </div>
            )) : <p className="text-slate-500">No agent runs yet. Start a workflow from a project.</p>}
          </div>
          <div className="mt-4 text-sm text-slate-600">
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
