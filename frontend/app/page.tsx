"use client";
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

const LAYERS = [["Today", "Which files are fragile right now", 100], ["Who", "Who has been working in each module", 88], ["Coupling", "Which files keep changing together", 74], ["Structure", "What depends on what, and where it loops", 62], ["History", "How the codebase got this way", 50]] as const;

export default function Home() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const go = useMutation({
    mutationFn: async (demo: boolean) => demo
      ? (await api<{ id: number }>("/api/demo/load", { method: "POST" })).id
      : (await api<{ repository_id: number }>("/api/repositories/analyze", { method: "POST", body: JSON.stringify({ url }) })).repository_id,
    onSuccess: (id) => router.push(`/repo/${id}`),
  });
  return (
    <main className="mx-auto max-w-4xl px-5 py-16">
      <p className="text-ochre font-semibold">Software Archaeologist</p>
      <h1 className="mt-3 text-4xl font-semibold sm:text-5xl">Dig into a codebase you didn’t write</h1>
      <p className="text-dust mt-4 max-w-xl">Paste a public GitHub repository. Its source and Git history are analyzed to map dependencies, risk and contribution patterns.</p>
      <form className="mt-8 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); go.mutate(false); }}>
        <input className="field grow" required aria-label="Repository URL" placeholder="https://github.com/owner/repository" value={url} onChange={(e) => setUrl(e.target.value)} />
        <button className="btn" disabled={go.isPending}>Analyze repository</button>
        <button type="button" className="field" disabled={go.isPending} onClick={() => go.mutate(true)}>Load demo repository</button>
      </form>
      {go.error && <p role="alert" className="text-rust mt-3">{go.error.message}</p>}
      <p className="text-dust mt-2 text-sm">The demo uses synthetic data.</p>
      <figure className="box mt-10">
        <figcaption className="text-dust text-sm">Sample dashboard (illustrative values)</figcaption>
        {[["orders/service.py", 82], ["core/db.py", 64], ["users/models.py", 31]].map(([f, v]) => <div key={f} className="mt-2 flex items-center gap-3 text-sm"><span className="w-36">{f}</span><span className="bg-rust h-3" style={{ width: `${Number(v) / 2}%` }} />{v}</div>)}
      </figure>
      <section aria-label="What you can find" className="mt-14">
        {LAYERS.map(([name, text, w], i) => (
          <div key={name} style={{ width: `${w}%`, opacity: 1 - i * 0.1 }} className="border-ochre border-l-4 bg-slab mb-1 flex flex-wrap gap-x-6 px-4 py-4">
            <b className="w-24">{name}</b><span className="text-dust">{text}</span>
          </div>
        ))}
      </section>
    </main>
  );
}