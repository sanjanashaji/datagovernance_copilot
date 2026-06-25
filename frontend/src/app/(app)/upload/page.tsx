"use client";

import { useCallback, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload,
  FileSpreadsheet,
  CheckCircle2,
  AlertCircle,
  Loader2,
  CloudUpload,
  FileJson,
  Table2,
} from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, UploadListItem, UploadResult } from "@/lib/api";

export default function UploadPage() {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploads, setUploads] = useState<UploadListItem[]>([]);
  const [formats, setFormats] = useState<string[]>([]);
  const [maxSize, setMaxSize] = useState(100);
  const [ownerTeam, setOwnerTeam] = useState("");
  const [purpose, setPurpose] = useState("");

  useEffect(() => {
    Promise.all([api.listUploads(), api.getSupportedFormats(), api.getOrganization()])
      .then(([u, f, org]) => {
        setUploads(u);
        setFormats(f.formats);
        setMaxSize(f.max_file_size_mb);
        setOwnerTeam(org.name);
      })
      .catch(() => {});
  }, []);

  const handleUpload = useCallback(
    async (file: File) => {
      setUploading(true);
      setError(null);
      setResult(null);
      try {
        const res = await api.uploadDataset(file, {
          owner_team: ownerTeam || undefined,
          purpose: purpose || undefined,
        });
        setResult(res);
        const updated = await api.listUploads();
        setUploads(updated);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed");
      } finally {
        setUploading(false);
      }
    },
    [ownerTeam, purpose]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) handleUpload(file);
    },
    [handleUpload]
  );

  return (
    <div>
      <PageHeader
        icon={Upload}
        title="Upload Datasets"
        description="Import your organization's data in any common format. Schema, PII detection, and quality checks run automatically."
        badge="Any Organization"
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <AnimatedCard className="p-8">
            <motion.div
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              animate={{
                borderColor: dragging ? "#6366f1" : "rgba(100,116,139,0.5)",
                scale: dragging ? 1.01 : 1,
              }}
              className="relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-600 bg-slate-900/40 px-6 py-16 text-center transition-colors"
            >
              <motion.div
                animate={{ y: dragging ? -8 : [0, -6, 0] }}
                transition={{ repeat: dragging ? 0 : Infinity, duration: 2.5 }}
                className="mb-6 flex h-20 w-20 items-center justify-center rounded-2xl bg-brand-600/20"
              >
                <CloudUpload className="h-10 w-10 text-brand-400" />
              </motion.div>
              <h3 className="text-lg font-semibold text-white">
                {dragging ? "Drop your file here" : "Drag & drop your dataset"}
              </h3>
              <p className="mt-2 text-sm text-slate-400">
                or click below to browse · Max {maxSize} MB
              </p>
              <label className="btn-primary mt-6 cursor-pointer">
                <input
                  type="file"
                  className="hidden"
                  accept={formats.map((f) => `.${f}`).join(",")}
                  onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])}
                  disabled={uploading}
                />
                {uploading ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="h-4 w-4 animate-spin" /> Processing...
                  </span>
                ) : (
                  "Choose File"
                )}
              </label>
            </motion.div>

            <div className="mt-6 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-400">Owner / Team</label>
                <input
                  className="input"
                  value={ownerTeam}
                  onChange={(e) => setOwnerTeam(e.target.value)}
                  placeholder="e.g. Finance Team"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-400">Purpose</label>
                <input
                  className="input"
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  placeholder="e.g. Quarterly reporting"
                />
              </div>
            </div>
          </AnimatedCard>

          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex items-start gap-3 rounded-xl border border-red-500/30 bg-red-500/10 p-4"
              >
                <AlertCircle className="h-5 w-5 shrink-0 text-red-400" />
                <p className="text-sm text-red-200">{error}</p>
              </motion.div>
            )}
            {result && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-6"
              >
                <div className="flex items-center gap-3 mb-4">
                  <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                  <h3 className="font-semibold text-white">Upload Successful</h3>
                </div>
                <p className="text-sm text-emerald-100 mb-4">{result.message}</p>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Stat label="Rows" value={result.row_count.toLocaleString()} />
                  <Stat label="Columns" value={String(result.column_count)} />
                  <Stat label="PII Columns" value={String(result.pii_columns_found)} />
                  <Stat label="Quality" value={result.quality_status} />
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="space-y-6">
          <AnimatedCard className="p-5" delay={0.1}>
            <h3 className="mb-3 flex items-center gap-2 font-semibold text-white">
              <FileSpreadsheet className="h-4 w-4 text-brand-400" />
              Supported Formats
            </h3>
            <div className="flex flex-wrap gap-2">
              {formats.map((f) => (
                <span key={f} className="rounded-lg bg-slate-800 px-2.5 py-1 text-xs font-mono text-slate-300">
                  .{f}
                </span>
              ))}
            </div>
            <p className="mt-3 text-xs text-slate-500">
              CSV, Excel, JSON, Parquet, XML, and more — works for any organization.
            </p>
          </AnimatedCard>

          <AnimatedCard className="p-5" delay={0.2}>
            <h3 className="mb-3 font-semibold text-white">What happens on upload?</h3>
            <ul className="space-y-3 text-sm text-slate-400">
              {[
                { icon: Table2, text: "Schema inferred automatically" },
                { icon: FileJson, text: "Registered in data catalog" },
                { icon: CheckCircle2, text: "PII columns classified" },
                { icon: AlertCircle, text: "Quality checks executed" },
              ].map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-center gap-2">
                  <Icon className="h-4 w-4 shrink-0 text-brand-400" />
                  {text}
                </li>
              ))}
            </ul>
          </AnimatedCard>

          <AnimatedCard className="p-5" delay={0.3}>
            <h3 className="mb-3 font-semibold text-white">Recent Uploads</h3>
            {uploads.length === 0 ? (
              <p className="text-sm text-slate-500">No datasets uploaded yet.</p>
            ) : (
              <ul className="space-y-2">
                {uploads.slice(0, 5).map((u) => (
                  <li key={u.upload_id} className="rounded-lg bg-slate-900/50 px-3 py-2">
                    <p className="truncate text-sm font-medium text-white">{u.original_filename}</p>
                    <p className="text-xs text-slate-500">
                      {u.row_count.toLocaleString()} rows · .{u.file_format}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </AnimatedCard>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-900/60 px-3 py-2 text-center">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="text-lg font-bold capitalize text-white">{value}</p>
    </div>
  );
}
