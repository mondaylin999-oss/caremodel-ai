import Link from "next/link";

const STEPS = [
  ["01", "Upload", "Bring requirements, dictionaries, and synthetic clinic datasets into one workspace."],
  ["02", "Analyze", "Specialized agents profile data, extract rules, and propose a relational model."],
  ["03", "Review", "Uncertain modeling choices pause for a human decision before the workflow continues."],
  ["04", "Export", "Inspect SQL, the ER diagram, validation results, and the engineering report."],
];

export default function LandingPage() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl flex-col gap-4 px-6 py-6 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <span className="brand-mark">CM</span>
          <div>
            <div className="display text-xl font-semibold">CareModel AI</div>
            <div className="text-xs text-[var(--muted)]">From Healthcare Data to Trusted Models.</div>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/login" className="btn-secondary whitespace-nowrap">Sign in</Link>
          <Link href="/register" className="btn-primary whitespace-nowrap">Create account</Link>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 pb-16 pt-6">
        <section className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div>
            <p className="page-kicker">Agentic healthcare data engineering</p>
            <h1 className="display mt-3 max-w-xl text-4xl font-semibold leading-tight md:text-5xl">
              Turn fragmented healthcare files into a validated data model.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-[var(--muted)]">
              CareModel AI coordinates specialized agents to read requirements, profile datasets,
              propose a relational model, validate it with deterministic checks, and pause for human
              approval when assumptions cannot be resolved safely.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link href="/login" className="btn-primary">Open the demo workspace</Link>
              <Link href="/register" className="btn-secondary">Start a new organization</Link>
            </div>
            <p className="mt-5 text-xs text-[var(--muted)]">
              Prototype only. Not a medical diagnosis tool and not a certified healthcare system.
            </p>
          </div>
          <div className="card overflow-hidden">
            <div className="bg-[var(--ink)] px-6 py-5 text-[#f4eee4]">
              <p className="text-xs uppercase tracking-[0.18em] text-[#d7b48a]">CareBridge demonstration</p>
              <h2 className="display mt-2 text-2xl">A guided walkthrough for the seeded clinic workspace.</h2>
            </div>
            <ol className="space-y-4 p-6">
              {STEPS.map(([num, title, copy]) => (
                <li key={num} className="flex gap-4">
                  <span className="display text-lg text-[var(--copper)]">{num}</span>
                  <div>
                    <div className="font-semibold">{title}</div>
                    <p className="mt-1 text-sm leading-6 text-[var(--muted)]">{copy}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
        <section className="mt-10 grid gap-4 md:grid-cols-3">
          {[
            ["Deterministic checks", "Quality scores, constraint tests, and SQL validation stay separate from demo narratives."],
            ["Human review", "Ambiguous relationships wait for approve, reject, edit, or clarify decisions."],
            ["Demo mode", "When no live LLM key is configured, agent responses stay labeled and deterministic."],
          ].map(([title, copy]) => (
            <div key={title} className="card p-5">
              <h2 className="text-lg font-semibold">{title}</h2>
              <p className="mt-2 text-sm leading-6 text-[var(--muted)]">{copy}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
