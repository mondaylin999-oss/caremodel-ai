import Link from "next/link";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#f4f7f8]">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div>
          <div className="text-lg font-semibold text-slate-900">CareModel AI</div>
          <div className="text-xs text-slate-500">From Healthcare Data to Trusted Models.</div>
        </div>
        <div className="flex gap-2">
          <Link href="/login" className="btn-secondary">Sign in</Link>
          <Link href="/register" className="btn-primary">Create account</Link>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-12">
        <section className="grid gap-8 md:grid-cols-2 md:items-center">
          <div>
            <p className="mb-3 text-sm font-medium text-teal-800">Agentic healthcare data engineering</p>
            <h1 className="text-4xl font-semibold tracking-tight text-slate-900">
              Turn fragmented healthcare files into a validated data model.
            </h1>
            <p className="mt-4 text-base leading-7 text-slate-600">
              CareModel AI coordinates specialized agents to read requirements, profile datasets,
              propose a relational model, validate it with deterministic checks, and pause for human
              approval when assumptions cannot be resolved safely.
            </p>
            <div className="mt-6 flex gap-3">
              <Link href="/login" className="btn-primary">Open the demo workspace</Link>
              <Link href="/register" className="btn-secondary">Start a new organization</Link>
            </div>
            <p className="mt-4 text-xs text-slate-500">
              Prototype only. Not a medical diagnosis tool and not a certified healthcare system.
            </p>
          </div>
          <div className="card p-6">
            <h2 className="text-sm font-semibold text-slate-800">CareBridge demonstration</h2>
            <ol className="mt-4 space-y-3 text-sm text-slate-600">
              <li>1. Upload requirements and synthetic clinic datasets.</li>
              <li>2. Run intake, analysis, profiling, modeling, and validation.</li>
              <li>3. Review data quality issues and ambiguous relationships.</li>
              <li>4. Approve decisions, then export SQL, the ER diagram, and the report.</li>
            </ol>
          </div>
        </section>
      </main>
    </div>
  );
}
