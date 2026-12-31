"use client";
import { useParams } from "next/navigation";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { State, useApi } from "@/components/ui";
import { FileRow } from "@/lib/api";

type Overview = { repository: { owner: string; name: string; description: string | null; stars: number; forks: number; languages: Record<string, number> | null; repo_created_at: string | null; repo_updated_at: string | null }; commits: number; contributors: number; files: number; source_files: number; dependencies: number };

export default function Dashboard() {
  const base = `/api/repositories/${useParams<{ id: string }>().id}`;
  const o = useApi<Overview>(`${base}/overview`);
  const top = useApi<{ items: FileRow[] }>(`${base}/importance?limit=8`);
  const debt = useApi<{ average: number }>(`${base}/technical-debt?limit=1`);
  const time = useApi<{ months: { month: string; commits: number }[] }>(`${base}/timeline?limit=1`);
  const notes = useApi<{ severity: string; message: string }[]>(`${base}/insights`);
  if (!o.data) return <State q={o} />;
  const r = o.data.repository;
  const stats = [["Files", o.data.files], ["Source files", o.data.source_files], ["Commits analyzed", o.data.commits], ["Contributors", o.data.contributors], ["Dependencies", o.data.dependencies], ["Average debt score", debt.data?.average ?? "–"], ["Stars", r.stars], ["Forks", r.forks]];
  const date = (d: string | null) => d ? new Date(d).toLocaleDateString() : "unknown";
  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-semibold">{r.owner}/{r.name}</h1>
        <p className="text-dust">{r.description}</p>
        <p className="text-dust text-sm">{Object.keys(r.languages ?? {}).join(", ")}. Created {date(r.repo_created_at)}, updated {date(r.repo_updated_at)}.</p>
      </header>
      <dl className="box grid grid-cols-2 gap-4 sm:grid-cols-4">{stats.map(([k, v]) => <div key={k}><dt className="text-dust text-sm">{k}</dt><dd className="text-2xl">{v}</dd></div>)}</dl>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="box"><h2 className="mb-2 font-semibold">Most important files</h2><State q={top} />
          {top.data?.items.map((f) => <div key={f.id} className="border-seam flex justify-between gap-3 border-t py-1 text-sm"><span className="truncate">{f.path}</span><b>{f.importance.toFixed(0)}</b></div>)}</section>
        <section className="box"><h2 className="mb-2 font-semibold">Architecture insights</h2><State q={notes} />
          {notes.data?.length === 0 && <p className="text-dust">No rules were triggered.</p>}
          <ul>{notes.data?.slice(0, 10).map((n, i) => <li key={i} className={`mb-2 border-l-2 pl-2 text-sm ${n.severity === "high" ? "border-rust" : "border-ochre"}`}>{n.message}</li>)}</ul></section>
      </div>
      <section className="box"><h2 className="font-semibold">Commits per month</h2><State q={time} />
        <ResponsiveContainer height={200}><BarChart data={time.data?.months}><XAxis dataKey="month" stroke="#9a978f" /><YAxis stroke="#9a978f" allowDecimals={false} /><Tooltip contentStyle={{ background: "#1f2125" }} /><Bar dataKey="commits" fill="#5fb3a1" /></BarChart></ResponsiveContainer></section>
    </div>
  );
}
