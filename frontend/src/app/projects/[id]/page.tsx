"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

export default function ProjectWorkspacePage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<any>(null);
  const [files, setFiles] = useState<any[]>([]);
  const [workflow, setWorkflow] = useState<any>(null);

  useEffect(() => {
    api(`/api/projects/${id}`).then(setProject);
    api<any[]>(`/api/projects/${id}/files`).then(setFiles);
    api(`/api/projects/${id}/workflow`).then(setWorkflow);
  }, [id]);

  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader
        kicker="CareBridge workspace"
        title={project?.name || "Project workspace"}
        description={project?.description}
        actions={<StatusBadge status={project?.status} />}
      />
      <div className="card p-5">
        <h2 className="text-lg font-semibold">Business request</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--muted)]">{project?.business_request}</p>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-3">
        <div className="metric-card"><div className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">Files</div><div className="display mt-2 text-3xl font-semibold">{files.length}</div></div>
        <div className="metric-card"><div className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">Workflow</div><div className="mt-3"><StatusBadge status={workflow?.workflow?.status || "not started"} /></div></div>
        <div className="metric-card"><div className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--muted)]">Current step</div><div className="mt-3 text-sm font-medium capitalize">{(workflow?.workflow?.current_step || "—").replaceAll("_", " ")}</div></div>
      </div>
      <div className="mt-5 flex flex-wrap gap-2">
        <Link className="btn-primary" href={`/projects/${id}/upload`}>Upload files</Link>
        <Link className="btn-secondary" href={`/projects/${id}/workflow`}>Open workflow</Link>
        <Link className="btn-secondary" href={`/projects/${id}/review`}>Review center</Link>
      </div>
    </AppShell>
  );
}
