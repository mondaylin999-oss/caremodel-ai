export function StatusBadge({ status }: { status?: string | null }) {
  const value = status || "unknown";
  const styles: Record<string, string> = {
    completed: "bg-[#e5f3ee] text-[#1b6b5a]",
    validated: "bg-[#e5f3ee] text-[#1b6b5a]",
    running: "bg-[#e8eef8] text-[#274472]",
    waiting: "bg-[#efe8dc] text-[#5c554b]",
    draft: "bg-[#efe8dc] text-[#5c554b]",
    ready: "bg-[#efe8dc] text-[#5c554b]",
    review: "bg-[#fff1d6] text-[#8a5a10]",
    requires_human_review: "bg-[#fff1d6] text-[#8a5a10]",
    pending: "bg-[#fff1d6] text-[#8a5a10]",
    failed: "bg-[#fde8e4] text-[#9b2c1a]",
    skipped: "bg-[#efe8dc] text-[#6d655a]",
    resolved: "bg-[#e5f3ee] text-[#1b6b5a]",
  };
  return <span className={`badge ${styles[value] || "bg-[#efe8dc] text-[#5c554b]"}`}>{value.replaceAll("_", " ")}</span>;
}
