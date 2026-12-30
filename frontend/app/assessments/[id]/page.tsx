"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Assessment, getAssessment, Rating, RATINGS, Result, saveReview } from "@/lib/api";

const COLOURS: Record<Rating, string> = {
  Met: "bg-green-100 text-green-900",
  "Partly met": "bg-orange-100 text-orange-900",
  "Not met": "bg-red-100 text-red-900",
};
const Badge = ({ rating }: { rating: Rating }) => <span className={`px-2 py-1 text-sm ${COLOURS[rating]}`}>{rating}</span>;

function Control({ initial }: { initial: Result }) {
  const [r, setR] = useState(initial);
  const [rating, setRating] = useState<Rating>(initial.reviewer_rating ?? initial.ai_rating);
  const [comment, setComment] = useState(initial.reviewer_comment ?? "");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (rating !== r.ai_rating && !comment.trim()) return setMessage("Add a comment to override the AI rating.");
    setBusy(true);
    try {
      setR(await saveReview(r.id, rating, comment));
      setMessage("Review saved.");
    } catch (err) {
      setMessage((err as Error).message);
    }
    setBusy(false);
  }

  return (
    <section className="mt-4 border border-slate-300 bg-white p-5">
      <h2 className="font-semibold">{r.name}</h2>
      <p className="text-sm text-slate-600">{r.description}</p>
      <p className="mt-3 flex flex-wrap items-center gap-2">
        AI rating <Badge rating={r.ai_rating} />
        Reviewer rating {r.reviewer_rating ? <Badge rating={r.reviewer_rating} /> : <span>none yet</span>}
        <span className="ml-auto text-sm">Status: {r.review_status}</span>
      </p>
      {r.evidence_verified === false && (
        <p className="mt-3 bg-orange-100 p-2 text-orange-900">Warning: the quoted evidence was not found in the document. Check the source.</p>
      )}
      <details className="mt-3">
        <summary className="cursor-pointer">Evidence and reason</summary>
        <blockquote className="mt-2 border-l-4 border-slate-300 pl-3">{r.ai_evidence ?? "No evidence found."}</blockquote>
        <p className="mt-2">{r.ai_reason}</p>
      </details>
      <form onSubmit={save} className="mt-4 grid gap-2">
        <label>Your rating{" "}
          <select value={rating} onChange={(e) => setRating(e.target.value as Rating)} className="border border-slate-400 p-1">
            {RATINGS.map((x) => <option key={x}>{x}</option>)}
          </select>
        </label>
        <label>Comment (required to override)
          <textarea value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} className="block w-full border border-slate-400 p-2" />
        </label>
        <div className="flex items-center gap-3">
          <button disabled={busy} className="bg-slate-900 px-4 py-2 text-white disabled:opacity-40">{busy ? "Saving…" : "Save review"}</button>
          <span role="status">{message}</span>
        </div>
      </form>
    </section>
  );
}

export default function Results() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<Assessment | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getAssessment(id).then(setData, (e: Error) => setError(e.message));
  }, [id]);

  if (error) return <p role="alert" className="text-red-700">{error}</p>;
  if (!data) return <p>Loading assessment…</p>;
  return (
    <>
      <h1 className="text-2xl font-semibold break-words">{data.filename}</h1>
      <p className="text-slate-600">Policy content check only, not a compliance certification.</p>
      {data.results.map((r) => <Control key={r.id} initial={r} />)}
    </>
  );
}
