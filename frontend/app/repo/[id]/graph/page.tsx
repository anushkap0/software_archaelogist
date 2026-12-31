"use client";
import { Background, Controls, ReactFlow } from "@xyflow/react";
import { useParams } from "next/navigation";
import { useState } from "react";
import FileDetail from "@/components/FileDetail";
import { State, useApi } from "@/components/ui";
import { Graph } from "@/lib/api";

function reach(start: number, edges: Graph["edges"], from: "source" | "target") {
  const to = from === "source" ? "target" : "source", seen = new Set<number>(), stack = [start];
  while (stack.length) { const n = stack.pop()!; for (const e of edges) if (e[from] === n && !seen.has(e[to])) { seen.add(e[to]); stack.push(e[to]); } }
  return seen;
}

export default function GraphPage() {
  const { id } = useParams<{ id: string }>();
  const [lang, setLang] = useState(""), [search, setSearch] = useState(""), [sel, setSel] = useState<number>();
  const q = useApi<Graph>(`/api/repositories/${id}/dependencies?limit=200&language=${encodeURIComponent(lang)}`);
  const edges = q.data?.edges ?? [];
  const up = sel ? reach(sel, edges, "source") : new Set<number>(), down = sel ? reach(sel, edges, "target") : new Set<number>();
  const cyclic = new Set(q.data?.cycles.flat());
  const folders = new Map<string, number>(), filled = new Map<number, number>();
  const nodes = (q.data?.nodes ?? []).map((n) => {
    const dir = n.path.split("/").slice(0, -1).join("/");
    if (!folders.has(dir)) folders.set(dir, folders.size);
    const col = folders.get(dir)!, row = filled.get(col) ?? 0;
    filled.set(col, row + 1);
    const hit = search !== "" && n.path.toLowerCase().includes(search.toLowerCase());
    const color = n.id === sel || hit ? "#d9a441" : up.has(n.id) ? "#5fb3a1" : down.has(n.id) ? "#8fa8e0" : cyclic.has(n.id) ? "#d4634a" : "#32353b";
    return { id: String(n.id), position: { x: col * 230, y: row * 70 }, data: { label: n.path.split("/").pop() },
      style: { background: "#1f2125", color: "#e8e4da", border: `2px solid ${color}`, opacity: search && !hit ? 0.35 : 1, width: 190 } };
  });
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-2">
        <input className="field" aria-label="Search graph" placeholder="Find a file" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="field" aria-label="Language" value={lang} onChange={(e) => setLang(e.target.value)}><option value="">All languages</option>{["Python", "JavaScript", "TypeScript", "Java", "C++"].map((l) => <option key={l}>{l}</option>)}</select>
      </div>
      <p className="text-dust mb-2 text-sm">Arrows point from a file to what it imports. Selected: ochre. Its dependencies: green. Its dependents: blue. Cycles: red.{q.data?.truncated && " Showing the 200 most important files."}</p>
      <State q={q} />
      <div className="box h-[65vh] !p-0">
        <ReactFlow colorMode="dark" fitView minZoom={0.05} nodes={nodes} onNodeClick={(_, n) => setSel(Number(n.id))} onPaneClick={() => setSel(undefined)}
          edges={edges.map((e) => ({ id: `${e.source}-${e.target}`, source: String(e.source), target: String(e.target), markerEnd: { type: "arrowclosed" as const }, style: { stroke: cyclic.has(e.source) && cyclic.has(e.target) ? "#d4634a" : "#6b6e75" } }))}><Background /><Controls /></ReactFlow>
      </div>
      {sel && <div className="mt-3"><FileDetail id={sel} /></div>}
    </div>
  );
}
