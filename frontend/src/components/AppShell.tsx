"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  ClipboardCheck,
  Database,
  FileCode2,
  FileText,
  FolderKanban,
  GitBranch,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Upload,
  Workflow,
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

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  return (
    <div className="min-h-screen">
      {menuOpen && (
        <button
          className="fixed inset-0 z-40 bg-[#13241f]/45 md:hidden"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-[17.5rem] flex-col bg-[var(--ink)] text-[#f4eee4] md:z-30 md:flex ${
          menuOpen ? "flex" : "hidden"
        }`}
      >
        <div className="border-b border-white/10 px-5 py-6">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="brand-mark">CM</span>
              <div>
                <div className="display text-xl font-semibold">CareModel AI</div>
                <div className="text-xs leading-5 text-[#c9d5cf]">Trusted healthcare models.</div>
              </div>
            </div>
            <button className="rounded-full p-1 text-[#f4eee4] md:hidden" onClick={() => setMenuOpen(false)} aria-label="Close navigation">
              <X size={18} />
            </button>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-2xl px-3 py-2.5 text-sm ${
                  active ? "bg-white/10 text-white" : "text-[#c9d5cf] hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon size={16} />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-white/10 p-4 text-xs text-[#c9d5cf]">
          <div className="mb-2 flex items-center gap-2 text-[#f4eee4]">
            <ShieldCheck size={14} />
            Prototype only
          </div>
          Not a certified clinical system.
        </div>
      </aside>
      <div className="md:pl-[17.5rem]">
        <header className="sticky top-0 z-40 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] bg-[#f7f2e9]/90 px-4 py-3 backdrop-blur md:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button className="btn-secondary md:hidden" onClick={() => setMenuOpen((open) => !open)} aria-label="Toggle navigation">
              {menuOpen ? <X size={16} /> : <Menu size={16} />}
            </button>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-[var(--foreground)]">{me?.organization_name || "Workspace"}</div>
              <div className="truncate text-xs text-[var(--muted)]">{me?.email}</div>
            </div>
          </div>
          <div className="flex flex-wrap items-center justify-end gap-2">
            {me?.demo_mode && (
              <span className="badge bg-[#fff1d6] text-[#8a5a10]">Demo mode: deterministic responses</span>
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
        <main className="px-4 py-7 md:px-8">{children}</main>
      </div>
    </div>
  );
}

export function ProjectNav({ projectId }: { projectId: string }) {
  const pathname = usePathname();
  const items = [
    { href: `/projects/${projectId}`, label: "Workspace", icon: FolderKanban },
    { href: `/projects/${projectId}/upload`, label: "Upload", icon: Upload },
    { href: `/projects/${projectId}/datasets`, label: "Datasets", icon: Database },
    { href: `/projects/${projectId}/quality`, label: "Quality", icon: Activity },
    { href: `/projects/${projectId}/workflow`, label: "Workflow", icon: Workflow },
    { href: `/projects/${projectId}/requirements`, label: "Requirements", icon: FileText },
    { href: `/projects/${projectId}/model`, label: "Model", icon: Database },
    { href: `/projects/${projectId}/er`, label: "ER diagram", icon: GitBranch },
    { href: `/projects/${projectId}/sql`, label: "SQL", icon: FileCode2 },
    { href: `/projects/${projectId}/validation`, label: "Validation", icon: ShieldCheck },
    { href: `/projects/${projectId}/review`, label: "Review", icon: ClipboardCheck },
    { href: `/projects/${projectId}/reports`, label: "Reports", icon: FileText },
    { href: `/projects/${projectId}/history`, label: "History", icon: History },
  ];
  return (
    <div className="mb-6">
      <div className="flex flex-wrap gap-2">
        {items.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold ${
                active
                  ? "bg-[var(--ink)] text-white"
                  : "bg-[var(--card)] text-[var(--muted)] ring-1 ring-[var(--line)] hover:text-[var(--foreground)]"
              }`}
            >
              <Icon size={13} />
              {item.label}
            </Link>
          );
        })}
      </div>
    </div>
  );
}
