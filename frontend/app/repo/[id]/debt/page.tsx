"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { heat, short, State, useApi } from "@/components/ui";

type Item = { id: number; path: string; score: number; risk: string; factors: Record<string, { measured: number; points: number }> };
const ADVICE: Record<string, string> = { change_count: "Frequent edits: stabilize its interface and add tests.", recent_changes: "Recent churn: review before adding more.", centrality: "Central file: change behind a stable interface.", coupling: "High coupling: split responsibilities.", complexity: "Many branches: extract and simplify conditions.", lines: "Large file: split by responsibility.", long_functions: "Long functions: break them up.", in_cycle: "Circular dependency: extract the shared part." };

export default function Debt() {
  const q = useApi<{ average: number; risk_counts: Record<string, number>; items: Item[] }>(`/api/repositories/${useParams<{ id: string }>().id}/technical-debt?limit=100`);
  const [open, setOpen] = useState<Item>();
  if (!q.data) return <State q={q} />;
  return (
    <div className="space-y-4">
      <p>Average score {q.data.average}. {["critical", "high", "moderate", "low"].map((r) => `${q.data.risk_counts[r] ?? 0} ${r}`).join(", ")}.</p>
      <p className="text-dust text-sm">Factor values are measured. Scores and suggestions are heuristics and will not find all debt.</p>
      <section className="box" aria-label="Debt heatmap"><div className="flex flex-wrap gap-1">{q.data.items.map((f) => <button key={f.id} onClick={() => setOpen(f)} title={`${f.path}: ${f.score}`} style={heat(f.score / 100)} className="rounded-sm px-2 py-3 text-xs">{short(f.path)}</button>)}</div></section>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="box"><h2 className="font-semibold">Refactoring priority</h2>{q.data.items.map((f) => <button key={f.id} onClick={() => setOpen(f)} className="border-seam flex w-full justify-between gap-3 border-t py-1 text-left text-sm"><span className="break-all">{f.path}</span><span>{f.risk} {f.score}</span></button>)}</section>
        {open && <section className="box text-sm"><h2 className="font-semibold break-all">{open.path}</h2>
          {Object.entries(open.factors).sort((a, b) => b[1].points - a[1].points).map(([k, v], i) => <div key={k} className="mt-2"><div className="flex justify-between"><span>{k.replace("_", " ")}: {+v.measured.toFixed(3)}</span><span>+{v.points}</span></div>{i < 3 && v.points > 0 && <p className="text-dust">{ADVICE[k]}</p>}</div>)}</section>}
      </div>
    </div>
  );
}
