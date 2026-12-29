"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

const STEPS = ["intake", "requirement_analyst", "dataset_profiler", "terminology", "model_architect", "validation", "correction", "human_review", "documentation"];

export default function WorkflowPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  const [selected, setSelected] = useState<any>(null);
  const [error, setError] = useState("");

  async function load() {
    setData(await api(`/api/projects/${id}/workflow`));
  }
  useEffect(() => {
    load().catch(() => undefined);
    const timer = setInterval(() => load().catch(() => undefined), 2000);
    return () => clearInterval(timer);
  }, [id]);

  async function start() {
    setError("");
    try {
      await api(`/api/projects/${id}/workflow/start`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start workflow");
    }
  }

  const agents = Object.fromEntries((data?.agents || []).map((a: any) => [a.agent_name, a]));

  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">AI agent workflow</h1>
        <button className="btn-primary" onClick={start}>Start workflow</button>
      </div>
      {data?.workflow?.demo_mode && <p className="mt-2 text-sm text-amber-800">Demo mode is active. Agent narratives are deterministic and labeled; validation results are computed, not invented.</p>}
      {error && <p className="mt-2 text-sm text-rose-700">{error}</p>}
      <div className="mt-5 grid gap-3 md:grid-cols-3">
        {STEPS.map((step) => {
          const agent = agents[step];
          return (
            <button key={step} className="card p-4 text-left" onClick={() => agent && api(`/api/agents/${agent.id}/output`).then(setSelected)}>
              <div className="flex items-center justify-between">
                <div className="font-medium">{step.replaceAll("_", " ")}</div>
                <StatusBadge status={agent?.status || (data?.workflow?.current_step === step ? data.workflow.status : "waiting")} />
              </div>
              <p className="mt-2 text-xs text-slate-500">{agent?.summary || "Waiting"}</p>
              {agent?.source && <p className="mt-1 text-[11px] text-slate-400">Source: {agent.source}</p>}
            </button>
          );
        })}
      </div>
      {selected && (
        <pre className="card mt-5 max-h-[420px] overflow-auto p-4 text-xs">{JSON.stringify(selected.output, null, 2)}</pre>
      )}
    </AppShell>
  );
}
