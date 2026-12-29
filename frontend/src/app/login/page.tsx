"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api, setToken } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("demo@caremodel.ai");
  const [password, setPassword] = useState("CareModelDemo123!");
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const result = await api<{ access_token: string }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(result.access_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="auth-shell">
      <aside className="auth-panel">
        <div className="flex items-center gap-3">
          <span className="brand-mark">CM</span>
          <div>
            <div className="display text-2xl">CareModel AI</div>
            <div className="text-sm text-[#c9d5cf]">From Healthcare Data to Trusted Models.</div>
          </div>
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.18em] text-[#d7b48a]">CareBridge walkthrough</p>
          <h2 className="display mt-3 max-w-md text-4xl leading-tight">Sign in with the prefilled demo account and open the seeded clinic project.</h2>
          <p className="mt-4 max-w-md text-sm leading-6 text-[#c9d5cf]">
            Demo mode uses deterministic responses. This prototype is not a certified clinical system.
          </p>
        </div>
        <p className="text-xs text-[#c9d5cf]">Prototype only. Not a medical diagnosis tool.</p>
      </aside>
      <div className="flex items-center justify-center px-4 py-10">
        <form onSubmit={onSubmit} className="card w-full max-w-md p-7">
          <p className="page-kicker">Workspace access</p>
          <h1 className="display mt-2 text-3xl font-semibold">Sign in to CareModel AI</h1>
          <p className="mt-2 text-sm text-[var(--muted)]">Demo account is prefilled for the CareBridge walkthrough.</p>
          <label className="mt-6 block text-sm font-medium">Email</label>
          <input className="input mt-1" value={email} onChange={(e) => setEmail(e.target.value)} />
          <label className="mt-4 block text-sm font-medium">Password</label>
          <input className="input mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
          <button className="btn-primary mt-6 w-full" type="submit">Sign in</button>
          <p className="mt-4 text-sm text-[var(--muted)]">
            No account? <Link href="/register" className="font-semibold text-[var(--pine)]">Register</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
