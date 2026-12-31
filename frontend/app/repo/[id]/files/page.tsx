"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import FileDetail from "@/components/FileDetail";
import { State, useApi } from "@/components/ui";
import { FileRow } from "@/lib/api";

export default function Files() {
  const { id } = useParams<{ id: string }>();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState<number>();
  const q = useApi<{ total: number; items: FileRow[] }>(`/api/repositories/${id}/files?limit=50&offset=${page * 50}&search=${encodeURIComponent(search)}`);
  const debt = useApi<{ items: { id: number; score: number }[] }>(`/api/repositories/${id}/technical-debt?limit=500`);
  const risk = new Map(debt.data?.items.map((d) => [d.id, d.score]));
  return (
    <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
      <section className="min-w-0">
        <input className="field mb-3 w-full" aria-label="Search files" placeholder="Search by path" value={search} onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
        <State q={q} />
        <div className="box overflow-x-auto"><table className="w-full text-left text-sm">
          <thead className="text-dust"><tr>{["File", "Importance", "Debt", "Changes", "Dependencies", "Contributors"].map((h) => <th key={h} className="pr-3">{h}</th>)}</tr></thead>
          <tbody>{q.data?.items.map((f) => <tr key={f.id} className="border-seam border-t"><td><button className="py-1 pr-3 text-left hover:underline" onClick={() => setOpen(f.id)}>{f.path}</button></td><td>{f.importance.toFixed(0)}</td><td>{risk.get(f.id)?.toFixed(0) ?? "–"}</td><td>{f.change_count}</td><td>{f.in_degree + f.out_degree}</td><td>{f.author_count}</td></tr>)}</tbody>
        </table></div>
        <div className="mt-3 flex gap-2"><button className="field" disabled={!page} onClick={() => setPage(page - 1)}>Previous</button><button className="field" disabled={(page + 1) * 50 >= (q.data?.total ?? 0)} onClick={() => setPage(page + 1)}>Next</button></div>
      </section>
      {open && <FileDetail id={open} />}
    </div>
  );
}
