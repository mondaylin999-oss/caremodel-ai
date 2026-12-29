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
    <div className="flex min-h-screen items-center justify-center px-4">
      <form onSubmit={onSubmit} className="card w-full max-w-md p-6">
        <h1 className="text-xl font-semibold">Sign in to CareModel AI</h1>
        <p className="mt-1 text-sm text-slate-500">Demo account is prefilled for the CareBridge walkthrough.</p>
        <label className="mt-5 block text-sm">Email</label>
        <input className="input mt-1" value={email} onChange={(e) => setEmail(e.target.value)} />
        <label className="mt-3 block text-sm">Password</label>
        <input className="input mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
        <button className="btn-primary mt-5 w-full" type="submit">Sign in</button>
        <p className="mt-4 text-sm text-slate-500">
          No account? <Link href="/register" className="text-teal-800">Register</Link>
        </p>
      </form>
    </div>
  );
}
