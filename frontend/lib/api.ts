const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...init })
    .catch(() => { throw new Error("Cannot reach the API. Check that the backend is running."); });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${res.status})`);
  }
  return res.json();
}

export type FileRow = { id: number; path: string; language: string | null; importance: number; change_count: number; author_count: number; in_degree: number; out_degree: number };
export type Graph = { nodes: FileRow[]; edges: { source: number; target: number }[]; cycles: number[][]; truncated: boolean };
export type Job = { repository_id: number; status: string; progress: number; error: string | null };
export type Detail = FileRow & { explanation: { factors: Record<string, { raw: number; points: number }> }; depends_on: { id: number; path: string }[]; used_by: { id: number; path: string }[] };
