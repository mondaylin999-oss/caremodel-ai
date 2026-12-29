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
    <div className="flex min-h-screen items-center justify-center px-4">
      <form onSubmit={onSubmit} className="card w-full max-w-md p-6">
        <h1 className="text-xl font-semibold">Create an organization</h1>
        {(["full_name", "email", "password", "organization_name"] as const).map((field) => (
          <div key={field} className="mt-3">
            <label className="block text-sm capitalize">{field.replace("_", " ")}</label>
            <input
              className="input mt-1"
              type={field === "password" ? "password" : "text"}
              value={form[field]}
              onChange={(e) => setForm({ ...form, [field]: e.target.value })}
            />
          </div>
        ))}
        {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
        <button className="btn-primary mt-5 w-full" type="submit">Create account</button>
        <p className="mt-4 text-sm text-slate-500">
          Already registered? <Link href="/login" className="text-teal-800">Sign in</Link>
        </p>
      </form>
    </div>
  );
}
