"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  Upload,
  Database,
  GitBranch,
  MessageSquare,
  ShieldCheck,
  Settings,
  Building2,
  ChevronRight,
  Sparkles,
} from "lucide-react";
import clsx from "clsx";

const navSections = [
  {
    label: "Overview",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, desc: "Summary & metrics" },
    ],
  },
  {
    label: "Data Management",
    items: [
      { href: "/upload", label: "Upload Datasets", icon: Upload, desc: "Import any format" },
      { href: "/catalog", label: "Data Catalog", icon: Database, desc: "Browse all assets" },
      { href: "/lineage", label: "Lineage", icon: GitBranch, desc: "Track data flows" },
    ],
  },
  {
    label: "Governance",
    items: [
      { href: "/quality", label: "Data Quality", icon: ShieldCheck, desc: "Monitor health" },
      { href: "/chat", label: "AI Copilot", icon: MessageSquare, desc: "Ask in plain English" },
    ],
  },
  {
    label: "Organization",
    items: [
      { href: "/settings", label: "Settings", icon: Settings, desc: "Org profile" },
    ],
  },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed left-0 top-0 z-40 flex h-screen w-64 flex-col border-r border-slate-700/50 bg-slate-900/95 backdrop-blur-xl">
      <div className="border-b border-slate-700/50 p-5">
        <Link href="/" className="group flex items-center gap-3">
          <motion.div
            whileHover={{ rotate: 360 }}
            transition={{ duration: 0.6 }}
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-purple-600"
          >
            <Sparkles className="h-5 w-5 text-white" />
          </motion.div>
          <div>
            <p className="text-sm font-bold text-white group-hover:text-brand-300 transition-colors">
              Data Governance
            </p>
            <p className="text-[10px] uppercase tracking-wider text-slate-500">Copilot Platform</p>
          </div>
        </Link>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4">
        {navSections.map((section) => (
          <div key={section.label} className="mb-6">
            <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              {section.label}
            </p>
            <ul className="space-y-1">
              {section.items.map(({ href, label, icon: Icon, desc }) => {
                const active = pathname === href;
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      className={clsx(
                        "group flex items-center gap-3 rounded-xl px-3 py-2.5 transition-all duration-200",
                        active
                          ? "bg-brand-600/20 text-white shadow-inner shadow-brand-500/10"
                          : "text-slate-400 hover:bg-slate-800/80 hover:text-white"
                      )}
                    >
                      <div
                        className={clsx(
                          "flex h-9 w-9 items-center justify-center rounded-lg transition-colors",
                          active ? "bg-brand-600 text-white" : "bg-slate-800 text-slate-400 group-hover:bg-slate-700 group-hover:text-white"
                        )}
                      >
                        <Icon className="h-4 w-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{label}</p>
                        <p className="truncate text-[11px] text-slate-500 group-hover:text-slate-400">{desc}</p>
                      </div>
                      {active && <ChevronRight className="h-4 w-4 shrink-0 text-brand-400" />}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-700/50 p-4">
        <div className="flex items-center gap-3 rounded-xl bg-slate-800/50 px-3 py-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-500/20">
            <Building2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-xs font-medium text-white">Your Organization</p>
            <Link href="/settings" className="text-[11px] text-brand-400 hover:text-brand-300">
              Configure profile →
            </Link>
          </div>
        </div>
      </div>
    </aside>
  );
}
