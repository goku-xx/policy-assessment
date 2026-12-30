"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Assessment, getAssessment, Rating, RATINGS, reportUrl, Result, saveReview } from "@/lib/api";

const COLOURS: Record<Rating, string> = {
  Met: "bg-green-100 text-green-900",
  "Partly met": "bg-orange-100 text-orange-900",
  "Not met": "bg-red-100 text-red-900",
};
const Badge = ({ rating }: { rating: Rating }) => <span className={`px-2 py-1 text-sm ${COLOURS[rating]}`}>{rating}</span>;

function Control({ initial: r, onSaved }: { initial: Result; onSaved: (r: Result) => void }) {
  const initial = r;
  const [rating, setRating] = useState<Rating>(initial.reviewer_rating ?? initial.ai_rating);
  const [comment, setComment] = useState(initial.reviewer_comment ?? "");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (rating !== r.ai_rating && !comment.trim()) return setMessage("Add a comment to override the AI rating.");
    setBusy(true);
    try {
      onSaved(await saveReview(r.id, rating, comment));
      setMessage("Review saved.");
    } catch (err) {
      setMessage((err as Error).message);
    }
    setBusy(false);
  }

  return (
    <section className="card mt-4">
      <h2 className="font-semibold">{r.name}</h2>
      <p className="text-sm text-slate-600">{r.description}</p>
      <p className="mt-3 flex flex-col items-start sm:flex-row sm:flex-wrap items-center gap-2">
        AI rating <Badge rating={r.ai_rating} />
        Reviewer rating {r.reviewer_rating ? <Badge rating={r.reviewer_rating} /> : <span>none yet</span>}
        <span className="text-sm sm:ml-auto">Status: {r.review_status}</span>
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
          <select value={rating} onChange={(e) => setRating(e.target.value as Rating)} className="mt-1 block w-full rounded-lg border border-slate-300 bg-white p-2 sm:ml-2 sm:inline-block sm:w-auto">
            {RATINGS.map((x) => <option key={x}>{x}</option>)}
          </select>
        </label>
        <label>Comment (required to override)
          <textarea value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} className="mt-1 block w-full rounded-lg border border-slate-300 p-2" />
        </label>
        <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center">
          <button disabled={busy} className="btn">{busy ? "Saving…" : "Save review"}</button>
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

  if (error) return <><Link href="/" className="mb-4 inline-block rounded-lg px-3 py-2 text-indigo-700 transition hover:bg-indigo-100">Back to upload</Link><p role="alert" className="text-red-700">{error}</p></>;
  if (!data) return <p>Loading assessment…</p>;
  const done = data.results.filter((r) => r.review_status !== "pending").length;
  const total = data.results.length;
  const update = (saved: Result) =>
    setData((d) => d && { ...d, results: d.results.map((x) => (x.id === saved.id ? saved : x)) });
  return (
    <>
      <Link href="/" className="mb-4 inline-block rounded-lg px-3 py-2 text-indigo-700 transition hover:bg-indigo-100">Back to upload</Link>
      <h1 className="text-2xl font-semibold break-words">{data.filename}</h1>
      <p className="text-slate-600">Policy content check only, not a compliance certification.</p>
      <div className="card mt-4">
        <p>{done} of {total} reviewed</p>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200">
          <div className="h-full bg-linear-to-r from-indigo-600 to-teal-500 transition-all duration-500" style={{ width: `${(done / total) * 100}%` }} />
        </div>
      </div>
      {data.results.map((r) => <Control key={r.id} initial={r} onSaved={update} />)}
      {done === total
        ? <a href={reportUrl(data.id)} className="btn mt-6">Download PDF report</a>
        : <p className="mt-6 text-slate-600">Save all {total} reviews to download the PDF report.</p>}
    </>
  );
}
