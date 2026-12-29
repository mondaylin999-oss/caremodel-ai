"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  Database,
  FileText,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { api, setToken } from "@/lib/api";

type Me = {
  full_name: string;
  email: string;
  organization_name?: string;
  demo_mode: boolean;
};

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    api<Me>("/api/auth/me")
      .then(setMe)
      .catch(() => router.push("/login"));
  }, [router]);

  return (
    <div className="min-h-screen bg-[#f4f7f8]">
      <aside className={`fixed inset-y-0 left-0 z-20 w-64 border-r border-slate-200 bg-white md:flex md:flex-col ${menuOpen ? "flex flex-col" : "hidden"}`}>
        <div className="border-b border-slate-200 px-5 py-5">
          <div className="text-lg font-semibold text-slate-900">CareModel AI</div>
          <div className="text-xs text-slate-500">From Healthcare Data to Trusted Models.</div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${
                  active ? "bg-teal-50 text-teal-800" : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                <Icon size={16} />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-slate-200 p-4 text-xs text-slate-500">
          <div className="mb-2 flex items-center gap-2 text-slate-700">
            <ShieldCheck size={14} />
            Prototype only
          </div>
          Not a certified clinical system.
        </div>
      </aside>
      <div className="md:pl-64">
        <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button className="btn-secondary md:hidden" onClick={() => setMenuOpen((open) => !open)} aria-label="Toggle navigation">
              {menuOpen ? <X size={16} /> : <Menu size={16} />}
            </button>
            <div>
              <div className="text-sm font-medium text-slate-800">{me?.organization_name || "Workspace"}</div>
              <div className="text-xs text-slate-500">{me?.email}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {me?.demo_mode && (
              <span className="badge bg-amber-50 text-amber-800">Demo mode: deterministic responses</span>
            )}
            <button
              className="btn-secondary"
              onClick={() => {
                setToken(null);
                router.push("/login");
              }}
            >
              <LogOut size={14} />
              Sign out
            </button>
          </div>
        </header>
        <main className="px-4 py-6 md:px-8">{children}</main>
      </div>
    </div>
  );
}

export function ProjectNav({ projectId }: { projectId: string }) {
  const pathname = usePathname();
  const items = [
    { href: `/projects/${projectId}`, label: "Workspace", icon: FolderKanban },
    { href: `/projects/${projectId}/upload`, label: "Upload", icon: FileText },
    { href: `/projects/${projectId}/datasets`, label: "Datasets", icon: Database },
    { href: `/projects/${projectId}/quality`, label: "Quality", icon: Activity },
    { href: `/projects/${projectId}/workflow`, label: "Workflow", icon: Activity },
    { href: `/projects/${projectId}/requirements`, label: "Requirements", icon: FileText },
    { href: `/projects/${projectId}/model`, label: "Model", icon: Database },
    { href: `/projects/${projectId}/er`, label: "ER diagram", icon: Database },
    { href: `/projects/${projectId}/sql`, label: "SQL", icon: FileText },
    { href: `/projects/${projectId}/validation`, label: "Validation", icon: ShieldCheck },
    { href: `/projects/${projectId}/review`, label: "Review", icon: ShieldCheck },
    { href: `/projects/${projectId}/reports`, label: "Reports", icon: FileText },
    { href: `/projects/${projectId}/history`, label: "History", icon: Activity },
  ];
  return (
    <div className="mb-6 flex flex-wrap gap-2">
      {items.map((item) => {
        const active = pathname === item.href;
        return (
          <Link
            key={item.href}
            href={item.href}
            className={`rounded-full px-3 py-1.5 text-xs font-medium ${
              active ? "bg-teal-700 text-white" : "bg-white text-slate-600 ring-1 ring-slate-200"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </div>
  );
}
