"use client";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function useApi<T>(path: string) {
  return useQuery({ queryKey: [path], queryFn: () => api<T>(path) });
}
export function State({ q }: { q: { isLoading: boolean; error: Error | null } }) {
  if (q.isLoading) return <p role="status" className="text-dust p-4">Loading…</p>;
  if (q.error) return <p role="alert" className="box text-rust">{q.error.message}</p>;
  return null;
}

export const heat = (v: number) => ({ background: `rgba(212,99,74,${Math.min(1, Math.max(0.08, v))})` });
export const short = (p: string) => p.split("/").slice(-2).join("/");
