"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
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
      <PageHeader
        kicker="Agents"
        title="AI agent workflow"
        actions={<button className="btn-primary" onClick={start}>Start workflow</button>}
      />
      {data?.workflow?.demo_mode && <p className="notice mb-4">Demo mode is active. Agent narratives are deterministic and labeled; validation results are computed, not invented.</p>}
      {error && <p className="mb-4 text-sm text-rose-700">{error}</p>}
      <div className="grid gap-3 md:grid-cols-3">
        {STEPS.map((step, index) => {
          const agent = agents[step];
          return (
            <button key={step} className="card p-5 text-left hover:bg-[#f7f1e6]" onClick={() => agent && api(`/api/agents/${agent.id}/output`).then(setSelected)}>
              <div className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--copper)]">Step {index + 1}</div>
              <div className="mt-2 flex items-center justify-between gap-3">
                <div className="font-semibold capitalize">{step.replaceAll("_", " ")}</div>
                <StatusBadge status={agent?.status || (data?.workflow?.current_step === step ? data.workflow.status : "waiting")} />
              </div>
              <p className="mt-2 text-xs leading-5 text-[var(--muted)]">{agent?.summary || "Waiting"}</p>
              {agent?.source && <p className="mt-1 text-[11px] text-[var(--muted)]">Source: {agent.source}</p>}
            </button>
          );
        })}
      </div>
      {selected && (
        <pre className="code-block mt-5 max-h-[420px]">{JSON.stringify(selected.output, null, 2)}</pre>
      )}
    </AppShell>
  );
}
