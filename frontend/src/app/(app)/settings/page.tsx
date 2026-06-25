"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Building2, Save, CheckCircle2 } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, Organization } from "@/lib/api";

export default function SettingsPage() {
  const [org, setOrg] = useState<Organization | null>(null);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getOrganization()
      .then(setOrg)
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    if (!org) return;
    setSaving(true);
    try {
      const updated = await api.updateOrganization({
        name: org.name,
        industry: org.industry,
        description: org.description,
        contact_email: org.contact_email,
      });
      setOrg(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="text-slate-400">Loading organization settings...</p>;
  }

  return (
    <div>
      <PageHeader
        icon={Building2}
        title="Organization Settings"
        description="Configure your organization profile. The platform adapts to any industry — healthcare, finance, retail, or government."
        badge="Multi-tenant Ready"
        action={
          <button onClick={handleSave} disabled={saving} className="btn-primary flex items-center gap-2">
            {saved ? <CheckCircle2 className="h-4 w-4" /> : <Save className="h-4 w-4" />}
            {saved ? "Saved!" : saving ? "Saving..." : "Save Changes"}
          </button>
        }
      />

      <AnimatedCard className="max-w-2xl p-8">
        <div className="space-y-6">
          <Field
            label="Organization Name"
            value={org?.name || ""}
            onChange={(v) => setOrg((o) => (o ? { ...o, name: v } : o))}
            placeholder="Acme Corporation"
          />
          <Field
            label="Industry"
            value={org?.industry || ""}
            onChange={(v) => setOrg((o) => (o ? { ...o, industry: v } : o))}
            placeholder="Healthcare, Finance, Retail, Technology..."
          />
          <Field
            label="Contact Email"
            value={org?.contact_email || ""}
            onChange={(v) => setOrg((o) => (o ? { ...o, contact_email: v } : o))}
            placeholder="data-team@yourcompany.com"
            type="email"
          />
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-300">Description</label>
            <textarea
              className="input min-h-[100px] resize-y"
              value={org?.description || ""}
              onChange={(e) => setOrg((o) => (o ? { ...o, description: e.target.value } : o))}
              placeholder="Brief description of your data governance goals..."
            />
          </div>
        </div>
      </AnimatedCard>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
        className="mt-8 grid gap-4 sm:grid-cols-3"
      >
        {[
          { title: "Upload Your Data", desc: "Bring datasets in any format — no vendor lock-in." },
          { title: "Auto Governance", desc: "PII, quality, and lineage applied on every upload." },
          { title: "AI Copilot", desc: "Ask questions about your data in plain English." },
        ].map((item, i) => (
          <AnimatedCard key={item.title} className="p-5" delay={0.1 * i}>
            <h4 className="font-semibold text-white">{item.title}</h4>
            <p className="mt-1 text-sm text-slate-400">{item.desc}</p>
          </AnimatedCard>
        ))}
      </motion.div>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  type = "text",
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
  type?: string;
}) {
  return (
    <div>
      <label className="mb-2 block text-sm font-medium text-slate-300">{label}</label>
      <input
        type={type}
        className="input"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </div>
  );
}
