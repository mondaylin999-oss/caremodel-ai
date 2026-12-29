"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

type Project = { id: string; name: string; description: string; status: string; is_demo: boolean };

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [request, setRequest] = useState("");

  async function load() {
    setProjects(await api<Project[]>("/api/projects"));
  }

  useEffect(() => {
    load().catch(() => undefined);
  }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    await api("/api/projects", {
      method: "POST",
      body: JSON.stringify({ name, description, business_request: request }),
    });
    setName("");
    setDescription("");
    setRequest("");
    await load();
  }

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold">Projects</h1>
      <form onSubmit={create} className="card mt-5 grid gap-3 p-4 md:grid-cols-2">
        <input className="input" placeholder="Project name" value={name} onChange={(e) => setName(e.target.value)} required />
        <input className="input" placeholder="Short description" value={description} onChange={(e) => setDescription(e.target.value)} />
        <textarea className="input md:col-span-2" placeholder="Business request" value={request} onChange={(e) => setRequest(e.target.value)} />
        <button className="btn-primary md:col-span-2" type="submit">Create project</button>
      </form>
      <div className="mt-5 space-y-3">
        {projects.map((project) => (
          <Link key={project.id} href={`/projects/${project.id}`} className="card flex items-center justify-between p-4 hover:bg-slate-50">
            <div>
              <div className="font-medium">{project.name}</div>
              <div className="text-sm text-slate-500">{project.description}</div>
            </div>
            <StatusBadge status={project.status} />
          </Link>
        ))}
      </div>
    </AppShell>
  );
}
