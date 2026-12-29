"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api, setToken } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    organization_name: "",
  });
  const [error, setError] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const result = await api<{ access_token: string }>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setToken(result.access_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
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
          <p className="text-xs uppercase tracking-[0.18em] text-[#d7b48a]">New organization</p>
          <h2 className="display mt-3 max-w-md text-4xl leading-tight">Create a workspace for requirements, datasets, and review decisions.</h2>
        </div>
        <p className="text-xs text-[#c9d5cf]">Prototype only. Not a certified clinical system.</p>
      </aside>
      <div className="flex items-center justify-center px-4 py-10">
        <form onSubmit={onSubmit} className="card w-full max-w-md p-7">
          <p className="page-kicker">Get started</p>
          <h1 className="display mt-2 text-3xl font-semibold">Create an organization</h1>
          {(["full_name", "email", "password", "organization_name"] as const).map((field) => (
            <div key={field} className="mt-4">
              <label className="block text-sm font-medium capitalize">{field.replace("_", " ")}</label>
              <input
                className="input mt-1"
                type={field === "password" ? "password" : "text"}
                value={form[field]}
                onChange={(e) => setForm({ ...form, [field]: e.target.value })}
              />
            </div>
          ))}
          {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
          <button className="btn-primary mt-6 w-full" type="submit">Create account</button>
          <p className="mt-4 text-sm text-[var(--muted)]">
            Already registered? <Link href="/login" className="font-semibold text-[var(--pine)]">Sign in</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
