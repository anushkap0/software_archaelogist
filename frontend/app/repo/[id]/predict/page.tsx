"use client";
import { useMutation } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";
import { State, useApi } from "@/components/ui";
import { api } from "@/lib/api";

type Bugs = { available: boolean; reason?: string; evaluation?: Record<string, number>; files: { path: string; risk: number }[] };
type Risk = { level: string; possibly_missing: string[]; suggested_reviewers: string[]; unknown_files: string[] };

export default function Predict() {
  const base = `/api/repositories/${useParams<{ id: string }>().id}`;
  const bugs = useApi<Bugs>(`${base}/bug-hotspots`);
  const path = useApi<{ id: number; path: string }[]>(`${base}/onboarding`);
  const [text, setText] = useState("");
  const pr = useMutation({ mutationFn: () => api<Risk>(`${base}/pr-risk`, { method: "POST", body: JSON.stringify({ files: text.split("\n").map((s) => s.trim()).filter(Boolean) }) }) });
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <section className="box text-sm"><h2 className="font-semibold">Bug hotspots</h2><State q={bugs} />
        {bugs.data?.reason && <p>{bugs.data.reason}</p>}
        {bugs.data?.evaluation && <p className="text-dust mb-2">Past test, share of top 10 that got a fix: model {bugs.data.evaluation.model}, most changed {bugs.data.evaluation.most_changed}, most past fixes {bugs.data.evaluation.most_past_fixes}.</p>}
        {bugs.data?.files.map((f) => <p key={f.path} className="flex justify-between gap-3"><span className="break-all">{f.path}</span><span>{f.risk}</span></p>)}</section>
      <section className="box text-sm"><h2 className="font-semibold">Read these first</h2><State q={path} /><ol className="list-decimal pl-5">{path.data?.map((f) => <li key={f.id} className="break-all">{f.path}</li>)}</ol></section>
      <section className="box text-sm lg:col-span-2"><h2 className="font-semibold">Pull request risk check</h2>
        <textarea className="field my-2 h-28 w-full" aria-label="Changed files" placeholder="One changed file path per line" value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn" disabled={!text.trim() || pr.isPending} onClick={() => pr.mutate()}>Check risk</button>
        {pr.error && <p role="alert" className="text-rust">{pr.error.message}</p>}
        {pr.data && <div className="mt-2"><p>Risk: {pr.data.level}</p><p>Also check: {pr.data.possibly_missing.join(", ") || "none"}</p><p>Suggested reviewers: {pr.data.suggested_reviewers.join(", ") || "none"}</p>{pr.data.unknown_files.length > 0 && <p className="text-dust">Not in the analysis: {pr.data.unknown_files.join(", ")}</p>}</div>}
      </section>
    </div>
  );
}
