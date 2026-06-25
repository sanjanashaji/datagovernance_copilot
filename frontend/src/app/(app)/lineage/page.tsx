"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { GitBranch } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, DataAsset, LineageData } from "@/lib/api";

export default function LineagePage() {
  const [assets, setAssets] = useState<DataAsset[]>([]);
  const [assetId, setAssetId] = useState("");
  const [lineage, setLineage] = useState<LineageData | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listAssets().then((a) => {
      setAssets(a);
      if (a.length > 0) setAssetId(a[0].asset_id);
    });
  }, []);

  useEffect(() => {
    if (!assetId) return;
    setLoading(true);
    api.getLineage(assetId).then(setLineage).finally(() => setLoading(false));
  }, [assetId]);

  const flow = lineage ? buildFlow(lineage) : [];

  return (
    <div>
      <PageHeader
        icon={GitBranch}
        title="Data Lineage"
        description="Visualize how data flows from uploads and sources through pipelines to dashboards and reports."
      />

      <div className="mb-6 flex flex-wrap gap-2">
        {assets.map((a) => (
          <button
            key={a.asset_id}
            onClick={() => setAssetId(a.asset_id)}
            className={`rounded-xl px-4 py-2 text-sm font-medium transition ${
              assetId === a.asset_id
                ? "bg-brand-600 text-white shadow-lg shadow-brand-500/25"
                : "border border-slate-600 text-slate-300 hover:border-brand-500"
            }`}
          >
            {a.name}
          </button>
        ))}
        {assets.length === 0 && (
          <p className="text-sm text-slate-400">Upload datasets to see lineage connections.</p>
        )}
      </div>

      <AnimatedCard className="p-8" delay={0.1}>
        {loading ? (
          <p className="py-12 text-center text-slate-400">Loading lineage...</p>
        ) : lineage && lineage.edges.length > 0 ? (
          <div className="space-y-8">
            <div className="flex flex-col items-center gap-1">
              {flow.map((step, i) => (
                <div key={i} className="flex flex-col items-center">
                  <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: i * 0.1 }}
                    whileHover={{ scale: 1.03 }}
                    className="rounded-xl border border-brand-500/40 bg-gradient-to-br from-brand-600/20 to-purple-600/10 px-8 py-4 text-center shadow-lg"
                  >
                    <p className="font-semibold text-white">{step.name}</p>
                    <p className="text-xs capitalize text-slate-400">{step.type}</p>
                  </motion.div>
                  {i < flow.length - 1 && (
                    <motion.div
                      animate={{ y: [0, 4, 0] }}
                      transition={{ repeat: Infinity, duration: 1.5 }}
                      className="my-2 text-2xl text-brand-400"
                    >
                      ↓
                    </motion.div>
                  )}
                </div>
              ))}
            </div>
            <div>
              <h4 className="mb-3 font-medium text-white">Relationships</h4>
              <div className="space-y-2">
                {lineage.edges.map((edge, i) => (
                  <div key={i} className="rounded-lg bg-slate-900/50 px-4 py-2.5 text-sm">
                    <span className="text-brand-300">{edge.source_name || edge.source}</span>
                    <span className="mx-2 text-slate-500">→</span>
                    <span className="text-white">{edge.target_name || edge.target}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <p className="py-12 text-center text-slate-400">No lineage found. Upload a dataset to create connections.</p>
        )}
      </AnimatedCard>
    </div>
  );
}

function buildFlow(lineage: LineageData) {
  const nodeMap = new Map(lineage.nodes.map((n) => [n.id, n]));
  const targets = new Set(lineage.edges.map((e) => e.target));
  const roots = lineage.nodes.filter((n) => !targets.has(n.id));
  const ordered: Array<{ name: string; type: string }> = [];
  const visited = new Set<string>();

  function walk(id: string) {
    if (visited.has(id)) return;
    visited.add(id);
    const node = nodeMap.get(id);
    if (node) ordered.push({ name: node.name, type: node.type });
    lineage.edges.filter((e) => e.source === id).forEach((e) => walk(e.target));
  }

  roots.forEach((r) => walk(r.id));
  if (ordered.length === 0 && lineage.nodes.length > 0) {
    return lineage.nodes.map((n) => ({ name: n.name, type: n.type }));
  }
  return ordered;
}
