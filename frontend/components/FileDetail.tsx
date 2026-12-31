"use client";
import { State, useApi } from "@/components/ui";
import { Detail } from "@/lib/api";

export default function FileDetail({ id }: { id: number }) {
  const q = useApi<Detail>(`/api/files/${id}`);
  const impact = useApi<{ id: number; path: string; cochange_rate: number; linked: boolean }[]>(`/api/files/${id}/impact`);
  if (!q.data) return <State q={q} />;
  const f = q.data;
  return (
    <aside className="box text-sm">
      <h2 className="font-semibold break-all">{f.path}</h2>
      <p className="my-2">Importance {f.importance} of 100. Changed {f.change_count} times by {f.author_count} contributors.</p>
      <h3 className="text-dust">Why this score</h3>
      {Object.entries(f.explanation.factors).map(([k, v]) => <div key={k} className="flex justify-between"><span>{k.replace("_", " ")} ({+v.raw.toFixed(3)})</span><span>+{v.points}</span></div>)}
      {([["Depends on", f.depends_on], ["Used by", f.used_by]] as const).map(([t, list]) => <div key={t} className="mt-2"><h3 className="text-dust">{t}</h3>{list.length ? list.map((x) => <p key={x.id} className="break-all">{x.path}</p>) : <p>None found</p>}</div>)}
      <div className="mt-2"><h3 className="text-dust">Likely to change with this file</h3><State q={impact} />
        {impact.data?.length === 0 && <p>Not enough evidence</p>}
        {impact.data?.map((x) => <p key={x.id} className="break-all">{x.path}: changed together {Math.round(x.cochange_rate * 100)}%{x.linked && ", directly linked"}</p>)}</div>
    </aside>
  );
}
