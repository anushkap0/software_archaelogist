"use client";
import { ReactFlow } from "@xyflow/react";
import { useParams } from "next/navigation";
import { heat, State, useApi } from "@/components/ui";

type Data = { note: string; leaderboard: { contributor_id: number; name: string; score: number; changes: number; files: number }[]; modules: { module: string; single_recent_contributor: boolean; owners: { contributor_id: number; share: number }[] }[] };
const COLORS = ["#d9a441", "#5fb3a1", "#8fa8e0", "#d4634a", "#b58ac9", "#9a978f"];

export default function Developers() {
  const q = useApi<Data>(`/api/repositories/${useParams<{ id: string }>().id}/contributors`);
  if (!q.data) return <State q={q} />;
  const people = q.data.leaderboard.slice(0, 10), mods = q.data.modules.slice(0, 20);
  const color = (id: number) => COLORS[Math.min(people.findIndex((p) => p.contributor_id === id) >>> 0, 5)];
  const look = { background: "#1f2125", color: "#e8e4da", border: "1px solid #32353b" };
  const nodes = [...people.map((p, i) => ({ id: `p${p.contributor_id}`, position: { x: 0, y: i * 60 }, data: { label: p.name }, style: look })),
    ...mods.map((m, i) => ({ id: `m${m.module}`, position: { x: 420, y: i * 60 }, data: { label: m.module }, style: look }))];
  const edges = mods.flatMap((m) => m.owners.filter((o) => people.some((p) => p.contributor_id === o.contributor_id)).map((o) => ({ id: `${m.module}-${o.contributor_id}`, source: `p${o.contributor_id}`, target: `m${m.module}`, style: { stroke: color(o.contributor_id), strokeWidth: 1 + o.share * 4 } })));
  return (
    <div className="space-y-4">
      <p className="text-dust text-sm">{q.data.note}</p>
      <section className="box overflow-x-auto"><h2 className="font-semibold">Leaderboard</h2><table className="w-full text-left text-sm"><thead className="text-dust"><tr><th>Contributor</th><th>Score</th><th>File changes</th><th>Files</th></tr></thead><tbody>{people.map((p) => <tr key={p.contributor_id} className="border-seam border-t"><td className="py-1" style={{ color: color(p.contributor_id) }}>{p.name}</td><td>{p.score}</td><td>{p.changes}</td><td>{p.files}</td></tr>)}</tbody></table></section>
      <section className="box h-96 !p-0" aria-label="Developer to module graph"><ReactFlow colorMode="dark" fitView nodes={nodes} edges={edges} /></section>
      <section className="box overflow-x-auto"><h2 className="font-semibold">Ownership and expertise heatmap</h2><p className="text-dust text-sm">Cells show each contributor’s share of changes in a module.</p>
        <table className="text-sm"><thead><tr><th />{people.map((p) => <th key={p.contributor_id} className="px-2">{p.name}</th>)}<th>Knowledge risk</th></tr></thead><tbody>{mods.map((m) => <tr key={m.module}><th className="pr-3 text-left font-normal">{m.module}</th>{people.map((p) => { const s = m.owners.find((o) => o.contributor_id === p.contributor_id)?.share; return <td key={p.contributor_id} style={s ? heat(s) : undefined} className="border-seam border text-center">{s ? `${Math.round(s * 100)}%` : ""}</td>; })}<td className="text-rust pl-3">{m.single_recent_contributor && "One recent contributor"}</td></tr>)}</tbody></table></section>
    </div>
  );
}
