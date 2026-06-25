"use client";

import { useEffect, useState } from "react";
import { Search, Database } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, DataAsset } from "@/lib/api";

export default function CatalogPage() {
  const [assets, setAssets] = useState<DataAsset[]>([]);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<DataAsset | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listAssets()
      .then((data) => { setAssets(data); setSelected(data[0] ?? null); })
      .finally(() => setLoading(false));
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) {
      const all = await api.listAssets();
      setAssets(all);
      setSelected(all[0] ?? null);
      return;
    }
    const results = await api.searchCatalog(query);
    const matched = await api.listAssets();
    const ids = new Set(results.map((r) => r.asset_id));
    const filtered = matched.filter((a) => ids.has(a.asset_id) || a.name.toLowerCase().includes(query.toLowerCase()));
    setAssets(filtered);
    setSelected(filtered[0] ?? null);
  };

  return (
    <div>
      <PageHeader
        icon={Database}
        title="Data Catalog"
        description="Browse and search all registered data assets — tables, datasets, pipelines, and dashboards."
      />

      <div className="mb-6 flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            className="input pl-10"
            placeholder="Search by name, column, or description..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
          />
        </div>
        <button onClick={handleSearch} className="btn-primary">Search</button>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <AnimatedCard className="overflow-hidden lg:col-span-1" delay={0.1}>
          <div className="border-b border-slate-700 px-4 py-3 text-sm font-medium text-slate-300">
            {loading ? "Loading..." : `${assets.length} assets`}
          </div>
          <div className="max-h-[600px] overflow-y-auto">
            {assets.map((asset) => (
              <button
                key={asset.asset_id}
                onClick={() => setSelected(asset)}
                className={`w-full border-b border-slate-700/50 px-4 py-3 text-left transition hover:bg-slate-700/30 ${
                  selected?.asset_id === asset.asset_id ? "bg-brand-600/10 border-l-2 border-l-brand-500" : ""
                }`}
              >
                <p className="font-medium text-white">{asset.name}</p>
                <p className="text-xs text-slate-400">{asset.asset_type} · {asset.owner_team || "Unassigned"}</p>
              </button>
            ))}
          </div>
        </AnimatedCard>

        <AnimatedCard className="p-6 lg:col-span-2" delay={0.15}>
          {selected ? (
            <AssetDetail asset={selected} />
          ) : (
            <p className="py-20 text-center text-slate-400">Select an asset or upload a dataset to get started.</p>
          )}
        </AnimatedCard>
      </div>
    </div>
  );
}

function AssetDetail({ asset }: { asset: DataAsset }) {
  return (
    <div className="space-y-4">
      <div>
        <span className="badge bg-brand-500/20 text-brand-300">{asset.asset_type}</span>
        <h3 className="mt-2 text-xl font-bold text-white">{asset.name}</h3>
        <p className="text-slate-400">{asset.description}</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        {[
          { label: "Owner", value: asset.owner_team || "—" },
          { label: "Schema", value: asset.schema_name || "—" },
          { label: "Purpose", value: asset.purpose || "—" },
          { label: "Consumers", value: asset.consumers.join(", ") || "—" },
        ].map(({ label, value }) => (
          <div key={label} className="rounded-lg bg-slate-900/50 p-3">
            <p className="text-xs text-slate-400">{label}</p>
            <p className="mt-1 text-sm text-white">{value}</p>
          </div>
        ))}
      </div>
      {asset.columns.length > 0 && (
        <div>
          <h4 className="mb-2 font-medium text-white">Columns ({asset.columns.length})</h4>
          <div className="overflow-x-auto rounded-lg border border-slate-700">
            <table className="w-full text-sm">
              <thead className="bg-slate-900/80 text-slate-400">
                <tr>
                  <th className="px-4 py-2 text-left">Name</th>
                  <th className="px-4 py-2 text-left">Type</th>
                  <th className="px-4 py-2 text-left">PII</th>
                </tr>
              </thead>
              <tbody>
                {asset.columns.map((col) => (
                  <tr key={col.column_name} className="border-t border-slate-700/50">
                    <td className="px-4 py-2 text-white">{col.column_name}</td>
                    <td className="px-4 py-2 text-slate-400">{col.data_type}</td>
                    <td className="px-4 py-2">
                      {col.is_pii ? (
                        <span className="badge bg-amber-500/20 text-amber-400">{col.pii_type}</span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
