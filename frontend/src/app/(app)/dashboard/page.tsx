"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  Database,
  Shield,
  AlertTriangle,
  CheckCircle,
  ArrowRight,
  Upload,
  MessageSquare,
  GitBranch,
} from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, DataAsset, Organization, QualityCheck } from "@/lib/api";

export default function DashboardPage() {
  const [assets, setAssets] = useState<DataAsset[]>([]);
  const [checks, setChecks] = useState<QualityCheck[]>([]);
  const [health, setHealth] = useState("checking");
  const [piiCount, setPiiCount] = useState(0);
  const [org, setOrg] = useState<Organization | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listAssets(), api.getQualityChecks(), api.getHealth(), api.getPIIAssets(), api.getOrganization()])
      .then(([a, c, h, pii, o]) => {
        setAssets(a);
        setChecks(c);
        setHealth(h.status);
        setPiiCount(pii.length);
        setOrg(o);
        setLoadError(null);
      })
      .catch((e) => {
        setHealth("unavailable");
        setLoadError(e instanceof Error ? e.message : "Unable to load dashboard");
      });
  }, []);

  const alerts = checks.filter((c) => c.status === "critical" || c.status === "warning").length;
  const uploaded = assets.filter((a) => a.asset_type === "dataset").length;

  return (
    <div>
      <PageHeader
        icon={LayoutDashboard}
        title={`Welcome${org?.name ? `, ${org.name}` : ""}`}
        description="Your organization's data governance command center — assets, quality, compliance, and AI assistance in one place."
        badge="Live Overview"
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={Database} label="Total Assets" value={assets.length} color="from-blue-500 to-cyan-500" delay={0} />
        <StatCard icon={Upload} label="Uploaded Datasets" value={uploaded} color="from-brand-500 to-purple-500" delay={0.05} />
        <StatCard icon={Shield} label="PII Tables" value={piiCount} color="from-amber-500 to-orange-500" delay={0.1} />
        <StatCard icon={AlertTriangle} label="Quality Alerts" value={alerts} color="from-red-500 to-rose-500" delay={0.15} />
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <AnimatedCard className="p-6" delay={0.2}>
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">Recent Assets</h3>
            <Link href="/catalog" className="flex items-center gap-1 text-sm text-brand-400 hover:text-brand-300">
              View catalog <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="space-y-2">
            {assets.slice(0, 5).map((asset, i) => (
              <motion.div
                key={asset.asset_id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.05 * i }}
                className="flex items-center justify-between rounded-xl bg-slate-900/50 px-4 py-3"
              >
                <div>
                  <p className="font-medium text-white">{asset.name}</p>
                  <p className="text-xs text-slate-400">{asset.owner_team || "Unassigned"} · {asset.asset_type}</p>
                </div>
                <span className="badge bg-brand-500/20 text-brand-300">{asset.asset_type}</span>
              </motion.div>
            ))}
            {assets.length === 0 && (
              <div className="rounded-xl bg-slate-900/50 px-4 py-6 text-center">
                <p className="text-sm text-slate-400">{loadError || "No assets yet."}</p>
                <Link href="/upload" className="mt-2 inline-block text-sm text-brand-400 hover:text-brand-300">
                  Upload your first dataset →
                </Link>
              </div>
            )}
          </div>
        </AnimatedCard>

        <AnimatedCard className="p-6" delay={0.25}>
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-white">Quality Monitoring</h3>
            <Link href="/quality" className="flex items-center gap-1 text-sm text-brand-400 hover:text-brand-300">
              View all <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="space-y-2">
            {checks.slice(0, 5).map((check) => (
              <div key={check.id} className="flex items-center justify-between rounded-xl bg-slate-900/50 px-4 py-3">
                <div>
                  <p className="font-medium text-white">{check.asset_name}</p>
                  <p className="text-xs text-slate-400">{check.metric_name}: {check.actual_value}</p>
                </div>
                <span className={`badge badge-${check.status}`}>{check.status}</span>
              </div>
            ))}
            {checks.length === 0 && (
              <p className="text-sm text-slate-400 px-4 py-3">{loadError || "No quality checks yet."}</p>
            )}
          </div>
        </AnimatedCard>
      </div>

      <AnimatedCard className="mt-8 p-6" delay={0.3}>
        <h3 className="mb-4 text-lg font-semibold text-white">Quick Actions</h3>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { href: "/upload", icon: Upload, title: "Upload Dataset", desc: "CSV, Excel, JSON, Parquet..." },
            { href: "/chat", icon: MessageSquare, title: "Ask Copilot", desc: "Natural language queries" },
            { href: "/lineage", icon: GitBranch, title: "View Lineage", desc: "Trace data dependencies" },
            { href: "/settings", icon: CheckCircle, title: "Org Settings", desc: "Configure your profile" },
          ].map(({ href, icon: Icon, title, desc }) => (
            <Link
              key={href}
              href={href}
              className="group rounded-xl border border-slate-700/50 p-4 transition hover:border-brand-500/50 hover:bg-brand-500/5"
            >
              <Icon className="mb-2 h-5 w-5 text-brand-400 transition group-hover:scale-110" />
              <p className="font-medium text-white">{title}</p>
              <p className="mt-1 text-xs text-slate-400">{desc}</p>
            </Link>
          ))}
        </div>
      </AnimatedCard>
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  color,
  delay,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: number;
  color: string;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
      whileHover={{ y: -4 }}
      className="card overflow-hidden p-5"
    >
      <div className="flex items-center gap-4">
        <div className={`flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br ${color} shadow-lg`}>
          <Icon className="h-6 w-6 text-white" />
        </div>
        <div>
          <p className="text-sm text-slate-400">{label}</p>
          <p className="text-2xl font-bold text-white">{value}</p>
        </div>
      </div>
    </motion.div>
  );
}
