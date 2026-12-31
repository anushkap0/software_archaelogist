"use client";
import { useQuery } from "@tanstack/react-query";
import { GitBranch, FileText, LayoutDashboard, Flame, Link2, Users, History, Target } from "lucide-react";
import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { api, Job } from "@/lib/api";
import { State } from "@/components/ui";

const STAGES = ["pending", "cloning", "parsing", "analyzing", "computing_metrics", "completed"];
const NAV = [["", "Overview", LayoutDashboard], ["/graph", "Dependencies", GitBranch], ["/files", "Files", FileText], ["/debt", "Technical debt", Flame], ["/cochange", "Co-change", Link2], ["/developers", "Developers", Users], ["/timeline", "Timeline", History], ["/predict", "Predictions", Target]] as const;

export default function RepoLayout({ children }: { children: React.ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const path = usePathname();
  const q = useQuery({ queryKey: ["status", id], queryFn: () => api<Job>(`/api/repositories/${id}/status`),
    refetchInterval: (s) => ["completed", "failed"].includes(s.state.data?.status ?? "") ? false : 2000 });
  const job = q.data;
  return (
    <div className="mx-auto max-w-6xl px-4 py-4">
      <nav className="border-seam mb-5 flex flex-wrap items-center gap-5 border-b pb-3">
        <Link href="/" className="text-ochre font-semibold">Software Archaeologist</Link>
        {NAV.map(([to, label, Icon]) => (
          <Link key={to} href={`/repo/${id}${to}`} className={`flex items-center gap-1 ${path === `/repo/${id}${to}` ? "" : "text-dust"}`}><Icon size={15} />{label}</Link>
        ))}
      </nav>
      <State q={q} />
      {job?.status === "completed" ? children : job && (
        <div className="box max-w-lg">
          <h1 className="text-xl font-semibold">{job.status === "failed" ? "Analysis failed" : "Analyzing repository"}</h1>
          {job.status === "failed" ? <p role="alert" className="text-rust mt-2">{job.error} <Link href="/" className="underline">Try again</Link></p> : <>
            <progress className="mt-3 w-full" max={100} value={job.progress} />
            <ol className="mt-2">{STAGES.map((s) => <li key={s} className={s === job.status ? "text-ochre" : "text-dust"}>{s.replace("_", " ")}</li>)}</ol>
          </>}
        </div>
      )}
    </div>
  );
}
