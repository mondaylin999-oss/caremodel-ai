"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";

export default function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const [reviews, setReviews] = useState<any[]>([]);
  const [reason, setReason] = useState("Reviewed against CareBridge operating notes.");

  async function load() {
    setReviews(await api(`/api/projects/${id}/reviews`));
  }
  useEffect(() => { load().catch(() => undefined); }, [id]);

  async function decide(review: any, decision: string, option?: string) {
    await api(`/api/reviews/${review.id}/decision`, {
      method: "POST",
      body: JSON.stringify({
        decision,
        selected_option: option || "",
        reason,
        clarification: decision === "clarify" ? reason : "",
        edited_value: decision === "edit" ? option || "" : "",
      }),
    });
    await load();
  }

  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <h1 className="text-2xl font-semibold">Human review center</h1>
      <p className="mt-1 text-sm text-slate-500">Approve, reject, edit, or clarify unresolved modeling decisions. The workflow resumes after pending items are resolved.</p>
      <textarea className="input mt-4" value={reason} onChange={(e) => setReason(e.target.value)} />
      <div className="mt-5 space-y-4">
        {reviews.map((review) => (
          <div key={review.id} className="card p-4">
            <div className="flex items-center justify-between">
              <h2 className="font-medium">{review.title}</h2>
              <StatusBadge status={review.status} />
            </div>
            <p className="mt-2 text-sm">{review.question}</p>
            <p className="mt-2 text-sm text-slate-500">{review.why_it_matters}</p>
            <ul className="mt-2 list-disc pl-5 text-xs text-slate-500">
              {(review.evidence || []).map((item: string, idx: number) => <li key={idx}>{item}</li>)}
            </ul>
            <p className="mt-2 text-xs text-slate-500">{review.consequences}</p>
            {review.decision && (
              <p className="mt-2 text-sm text-teal-800">
                Decision: {review.decision.decision}
                {review.decision.selected_option ? ` · ${review.decision.selected_option}` : ""}
                {review.decision.reason ? ` · ${review.decision.reason}` : ""}
              </p>
            )}
            {review.status === "pending" && (
              <div className="mt-3 flex flex-wrap gap-2">
                {(review.options || []).map((option: any) => (
                  <button key={option.id} className="btn-primary" onClick={() => decide(review, "approve", option.id)}>{option.label}</button>
                ))}
                <button className="btn-secondary" onClick={() => decide(review, "reject")}>Reject</button>
                <button className="btn-secondary" onClick={() => decide(review, "clarify")}>Add clarification</button>
                <button className="btn-secondary" onClick={() => decide(review, "resuggest")}>Request another suggestion</button>
              </div>
            )}
          </div>
        ))}
        {!reviews.length && <p className="text-sm text-slate-500">No review requests yet. Start the workflow first.</p>}
      </div>
    </AppShell>
  );
}
