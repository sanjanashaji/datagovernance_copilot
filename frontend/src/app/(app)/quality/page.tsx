"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, QualityCheck } from "@/lib/api";

export default function QualityPage() {
  const [checks, setChecks] = useState<QualityCheck[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getQualityChecks().then(setChecks).finally(() => setLoading(false));
  }, []);

  const grouped = checks.reduce<Record<string, QualityCheck[]>>((acc, check) => {
    (acc[check.asset_name] ||= []).push(check);
    return acc;
  }, {});

  return (
    <div>
      <PageHeader
        icon={ShieldCheck}
        title="Data Quality"
        description="Monitor missing values, duplicates, freshness, and schema drift across all your datasets."
      />

      {loading ? (
        <p className="text-slate-400">Loading quality checks...</p>
      ) : Object.keys(grouped).length === 0 ? (
        <AnimatedCard className="p-12 text-center" delay={0.1}>
          <p className="text-slate-400">No quality checks yet. Upload a dataset to run automatic quality analysis.</p>
        </AnimatedCard>
      ) : (
        <div className="grid gap-4">
          {Object.entries(grouped).map(([assetName, assetChecks], idx) => (
            <AnimatedCard key={assetName} className="p-6" delay={0.05 * idx}>
              <h3 className="mb-4 text-lg font-semibold text-white">{assetName}</h3>
              <div className="grid gap-3 sm:grid-cols-3">
                {assetChecks.map((check) => (
                  <div key={check.id} className="rounded-xl bg-slate-900/50 p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-medium text-white">{check.metric_name}</p>
                      <span className={`badge badge-${check.status}`}>{check.status}</span>
                    </div>
                    <div className="mt-3 space-y-1 text-xs text-slate-400">
                      <p>Expected: {check.expected_value ?? "—"}</p>
                      <p>Current: {check.actual_value ?? "—"}</p>
                    </div>
                  </div>
                ))}
              </div>
            </AnimatedCard>
          ))}
        </div>
      )}
    </div>
  );
}
