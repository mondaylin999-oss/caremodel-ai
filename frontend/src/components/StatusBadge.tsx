export function StatusBadge({ status }: { status?: string | null }) {
  const value = status || "unknown";
  const styles: Record<string, string> = {
    completed: "bg-teal-50 text-teal-800",
    validated: "bg-teal-50 text-teal-800",
    running: "bg-blue-50 text-blue-800",
    waiting: "bg-slate-100 text-slate-700",
    draft: "bg-slate-100 text-slate-700",
    ready: "bg-slate-100 text-slate-700",
    review: "bg-amber-50 text-amber-800",
    requires_human_review: "bg-amber-50 text-amber-800",
    pending: "bg-amber-50 text-amber-800",
    failed: "bg-rose-50 text-rose-800",
    skipped: "bg-slate-100 text-slate-600",
    resolved: "bg-teal-50 text-teal-800",
  };
  return <span className={`badge ${styles[value] || "bg-slate-100 text-slate-700"}`}>{value.replaceAll("_", " ")}</span>;
}
