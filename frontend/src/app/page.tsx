import Link from "next/link";
import { ArrowRight, ShieldCheck, Database, Activity, Lock, Upload, Building2 } from "lucide-react";

export default function LandingPage() {
  return (
    <div className="relative min-h-screen overflow-hidden text-white">
      <div className="absolute inset-0 bg-[linear-gradient(-45deg,#0f172a,#1e1b4b,#312e81,#0f172a)] bg-[length:400%_400%] animate-gradient opacity-70" />
      <div className="animate-float absolute left-1/4 top-1/4 h-96 w-96 rounded-full bg-indigo-600/30 blur-3xl" />
      <div className="animate-float-delayed absolute right-1/4 top-1/3 h-96 w-96 rounded-full bg-purple-600/25 blur-3xl" />

      <header className="relative z-10 border-b border-white/10 bg-slate-900/30 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-brand-400" />
            <span className="font-bold">Data Governance Copilot</span>
          </div>
          <div className="flex items-center gap-4">
            <Link href="/settings" className="text-sm text-slate-300 hover:text-white">Setup Org</Link>
            <Link href="/dashboard" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium hover:bg-brand-500">
              Open App
            </Link>
          </div>
        </div>
      </header>

      <div className="relative z-10 mx-auto max-w-6xl px-6 py-20 text-center">
        <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-1.5 backdrop-blur-md">
          <Building2 className="h-4 w-4 text-brand-400" />
          <span className="text-sm">Built for any organization — healthcare, finance, retail, government</span>
        </div>

        <h1 className="text-5xl font-extrabold leading-tight md:text-6xl">
          Govern Your Data
          <br />
          <span className="bg-gradient-to-r from-brand-400 to-purple-400 bg-clip-text text-transparent">
            Upload · Discover · Monitor
          </span>
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-300">
          Upload datasets in any format. Automatically catalog schemas, detect PII, monitor quality, and ask the AI copilot anything about your data.
        </p>

        <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
          <Link
            href="/upload"
            className="group flex items-center gap-2 rounded-full bg-brand-600 px-8 py-4 font-bold shadow-lg shadow-brand-500/30 transition hover:scale-105 hover:bg-brand-500"
          >
            <Upload className="h-5 w-5" />
            Upload Your Data
            <ArrowRight className="h-5 w-5 transition group-hover:translate-x-1" />
          </Link>
          <Link
            href="/dashboard"
            className="rounded-full border border-white/20 px-8 py-4 font-bold text-slate-200 backdrop-blur-sm transition hover:bg-white/10"
          >
            View Dashboard
          </Link>
        </div>

        <div id="features" className="mt-24 grid gap-6 text-left md:grid-cols-2 lg:grid-cols-4">
          <FeatureCard icon={<Upload className="h-7 w-7 text-cyan-400" />} title="Any Format" desc="CSV, Excel, JSON, Parquet, XML, TSV — upload what you have." />
          <FeatureCard icon={<Database className="h-7 w-7 text-blue-400" />} title="Auto Catalog" desc="Schema inferred and indexed for semantic search instantly." />
          <FeatureCard icon={<Activity className="h-7 w-7 text-green-400" />} title="Lineage & Quality" desc="Track data flows and catch quality issues automatically." />
          <FeatureCard icon={<Lock className="h-7 w-7 text-rose-400" />} title="PII & Compliance" desc="Sensitive columns classified for GDPR, HIPAA, PCI DSS." />
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, desc }: { icon: React.ReactNode; title: string; desc: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-lg transition hover:-translate-y-1 hover:bg-white/10">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-slate-800/80">{icon}</div>
      <h3 className="font-bold text-white">{title}</h3>
      <p className="mt-2 text-sm text-slate-400">{desc}</p>
    </div>
  );
}
