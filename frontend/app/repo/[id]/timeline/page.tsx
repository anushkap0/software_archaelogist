"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Bar, BarChart, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { State, useApi } from "@/components/ui";

type Data = { months: Record<string, string | number>[]; commits: { sha: string; message: string; author: string; committed_at: string }[]; snapshots: { at: string; sha?: string; languages: Record<string, number>; [k: string]: unknown }[] };
type Commit = { message: string; files: { path: string; change: string; additions: number; deletions: number }[] };
const COLORS = ["#5fb3a1", "#d9a441", "#d4634a", "#8fa8e0", "#b58ac9"];

function Chart({ title, data, x, keys, line }: { title: string; data: object[]; x: string; keys: string[]; line?: boolean }) {
  const C = line ? LineChart : BarChart;
  return (
    <section className="box"><h2 className="font-semibold">{title}</h2><ResponsiveContainer height={220}><C data={data}><XAxis dataKey={x} stroke="#9a978f" /><YAxis stroke="#9a978f" allowDecimals={false} /><Tooltip contentStyle={{ background: "#1f2125" }} /><Legend />
      {keys.map((k, i) => line ? <Line key={k} dataKey={k} stroke={COLORS[i % 5]} /> : <Bar key={k} dataKey={k} fill={COLORS[i % 5]} />)}</C></ResponsiveContainer></section>
  );
}
function CommitView({ base, sha }: { base: string; sha: string }) {
  const q = useApi<Commit>(`${base}/commits/${sha}`);
  if (!q.data) return <State q={q} />;
  return <section className="box text-sm"><h2 className="font-semibold">{q.data.message}</h2>{q.data.files.map((f) => <p key={f.path} className="break-all">{f.change} {f.path} (+{f.additions} −{f.deletions})</p>)}</section>;
}

export default function Timeline() {
  const base = `/api/repositories/${useParams<{ id: string }>().id}`;
  const [start, setStart] = useState(""), [end, setEnd] = useState(""), [sha, setSha] = useState(""), [snap, setSnap] = useState(0);
  const q = useApi<Data>(`${base}/timeline?limit=100${start ? `&start=${start}T00:00:00Z` : ""}${end ? `&end=${end}T23:59:59Z` : ""}`);
  const snaps = (q.data?.snapshots ?? []).map((s) => ({ ...s, ...s.languages, date: s.at.slice(0, 10) }));
  const picked = snaps[Math.min(snap, snaps.length - 1)] as Record<string, unknown> | undefined;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">{([["From", start, setStart], ["To", end, setEnd]] as const).map(([l, v, set]) => <label key={l}>{l} <input type="date" className="field" value={v} onChange={(e) => set(e.target.value)} /></label>)}</div>
      <State q={q} />
      {q.data && <>
        <Chart title="Commits and contributors" data={q.data.months} x="month" keys={["commits", "contributors"]} />
        <Chart title="File additions, modifications and deletions" data={q.data.months} x="month" keys={["added", "modified", "deleted"]} />
        <Chart line title="Structural debt and dependency trends" data={snaps} x="date" keys={["dependencies", "files_in_cycles", "complexity", "long_functions"]} />
        <Chart title="Languages over time (files)" data={snaps} x="date" keys={[...new Set(q.data.snapshots.flatMap((s) => Object.keys(s.languages)))]} />
        {picked && <section className="box"><label>Snapshot <select className="field" value={snap} onChange={(e) => setSnap(+e.target.value)}>{snaps.map((s, i) => <option key={s.at} value={i}>{s.date}</option>)}</select></label>
          <dl className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">{["files", "dependencies", "files_in_cycles", "complexity", "long_functions", "edges_added", "edges_removed"].map((k) => <div key={k}><dt className="text-dust text-sm">{k.replaceAll("_", " ")}</dt><dd className="text-xl">{String(picked[k])}</dd></div>)}</dl></section>}
        <section className="box"><h2 className="font-semibold">Commits</h2><div className="max-h-72 overflow-y-auto">{q.data.commits.map((c) => <button key={c.sha} onClick={() => setSha(c.sha)} className="border-seam block w-full border-t py-1 text-left text-sm">{c.committed_at.slice(0, 10)} {c.author}: {c.message}</button>)}</div></section>
        {sha && <CommitView base={base} sha={sha} />}
      </>}
    </div>
  );
}
