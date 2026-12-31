"use client";
import { useParams } from "next/navigation";
import { heat, short, State, useApi } from "@/components/ui";

type Pair = { a: string; b: string; shared_commits: number; score: number; cross_module: boolean; refactor_candidate: boolean };

export default function Cochange() {
  const q = useApi<{ pairs: Pair[] }>(`/api/repositories/${useParams<{ id: string }>().id}/cochange?limit=100`);
  if (!q.data) return <State q={q} />;
  const { pairs } = q.data;
  if (!pairs.length) return <p className="box">No file pair changed together at least twice.</p>;
  const files = [...new Set(pairs.flatMap((p) => [p.a, p.b]))].slice(0, 15);
  const score = new Map(pairs.flatMap((p) => [[`${p.a}|${p.b}`, p.score], [`${p.b}|${p.a}`, p.score]] as [string, number][]));
  return (
    <div className="space-y-4">
      <section className="box overflow-x-auto"><h2 className="mb-2 font-semibold">Coupling matrix</h2>
        <table className="text-xs"><thead><tr><th />{files.map((f, i) => <th key={f} title={f} className="w-9">{i + 1}</th>)}</tr></thead>
          <tbody>{files.map((a, i) => <tr key={a}><th className="pr-2 text-left font-normal whitespace-nowrap">{i + 1}. {short(a)}</th>{files.map((b) => { const s = score.get(`${a}|${b}`); return <td key={b} title={s ? `${a} + ${b}: ${s}` : undefined} style={s ? heat(s) : undefined} className="border-seam h-9 border text-center">{s?.toFixed(1)}</td>; })}</tr>)}</tbody></table></section>
      <section className="box overflow-x-auto"><h2 className="font-semibold">Pairs that change together</h2>
        <p className="text-dust text-sm">Score is Jaccard similarity of commit sets. It shows correlation, not cause.</p>
        <table className="w-full text-left text-sm"><tbody>{pairs.map((p) => <tr key={p.a + p.b} className="border-seam border-t"><td className="py-1 pr-3">{p.a}<br />{p.b}</td><td className="pr-3">{p.shared_commits} commits</td><td className="pr-3">{p.score}</td><td>{p.refactor_candidate ? "Consider refactoring together" : p.cross_module && p.score >= 0.5 ? "Suspicious cross-module coupling" : ""}</td></tr>)}</tbody></table></section>
    </div>
  );
}
