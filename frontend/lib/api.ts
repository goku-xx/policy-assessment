const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export const RATINGS = ["Met", "Partly met", "Not met"] as const;
export type Rating = (typeof RATINGS)[number];
export type Result = {
  id: number; code: string; name: string; description: string;
  ai_rating: Rating; ai_evidence: string | null; ai_reason: string; evidence_verified: boolean | null;
  review_status: "pending" | "accepted" | "overridden";
  reviewer_rating: Rating | null; reviewer_comment: string | null; reviewed_at: string | null;
};
export type Assessment = { id: number; filename: string; created_at: string; results: Result[] };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, init).catch(() => {
    throw new Error("Cannot reach the server. Check that the backend is running.");
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(typeof body?.detail === "string" ? body.detail : "The request failed.");
  return body as T;
}

export const analyze = (file: File) => {
  const data = new FormData();
  data.append("file", file);
  return request<Assessment>("/api/analyze", { method: "POST", body: data });
};
export const getAssessment = (id: string) => request<Assessment>(`/api/assessments/${id}`);
export const saveReview = (id: number, rating: Rating, comment: string) =>
  request<Result>(`/api/assessment-results/${id}/review`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating, comment }),
  });
export const reportUrl = (id: number) => `${BASE}/api/assessments/${id}/report`;
