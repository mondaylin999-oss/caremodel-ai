"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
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
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">{project?.name || "Project workspace"}</h1>
          <p className="mt-1 text-sm text-slate-500">{project?.description}</p>
        </div>
        <StatusBadge status={project?.status} />
      </div>
      <div className="card mt-5 p-4">
        <h2 className="font-medium">Business request</h2>
        <p className="mt-2 text-sm text-slate-600">{project?.business_request}</p>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-3">
        <div className="card p-4"><div className="text-xs text-slate-500">Files</div><div className="text-2xl font-semibold">{files.length}</div></div>
        <div className="card p-4"><div className="text-xs text-slate-500">Workflow</div><div className="mt-2"><StatusBadge status={workflow?.workflow?.status || "not started"} /></div></div>
        <div className="card p-4"><div className="text-xs text-slate-500">Current step</div><div className="mt-2 text-sm">{workflow?.workflow?.current_step || "—"}</div></div>
      </div>
      <div className="mt-5 flex flex-wrap gap-2">
        <Link className="btn-primary" href={`/projects/${id}/upload`}>Upload files</Link>
        <Link className="btn-secondary" href={`/projects/${id}/workflow`}>Open workflow</Link>
        <Link className="btn-secondary" href={`/projects/${id}/review`}>Review center</Link>
      </div>
    </AppShell>
  );
}
