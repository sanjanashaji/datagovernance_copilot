"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  Edge,
  Handle,
  MarkerType,
  MiniMap,
  Node,
  NodeProps,
  Position,
  ReactFlow,
} from "@xyflow/react";
import { AlertTriangle, CheckCircle2, Columns3, Database, GitBranch, Shield, Sparkles, Waypoints } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api, DataAsset, LineageData } from "@/lib/api";

type LineageNodeData = {
  label: string;
  type: string;
  metadata: Record<string, unknown>;
};

const nodeTypes = { lineage: LineageNodeCard };

const TYPE_STYLES: Record<string, { accent: string; icon: typeof Database; label: string }> = {
  organization: { accent: "border-sky-400/60 bg-sky-500/10 text-sky-200", icon: Waypoints, label: "Organization" },
  upload: { accent: "border-violet-400/60 bg-violet-500/10 text-violet-200", icon: Sparkles, label: "Upload" },
  source: { accent: "border-violet-400/60 bg-violet-500/10 text-violet-200", icon: Sparkles, label: "Source" },
  dataset: { accent: "border-brand-400/70 bg-brand-500/15 text-brand-100", icon: Database, label: "Dataset" },
  table: { accent: "border-brand-400/70 bg-brand-500/15 text-brand-100", icon: Database, label: "Dataset" },
  column: { accent: "border-slate-400/50 bg-slate-700/60 text-slate-100", icon: Columns3, label: "Column" },
  pii: { accent: "border-rose-400/70 bg-rose-500/15 text-rose-100", icon: Shield, label: "PII" },
  quality: { accent: "border-emerald-400/60 bg-emerald-500/10 text-emerald-100", icon: CheckCircle2, label: "Quality" },
  pipeline: { accent: "border-amber-400/60 bg-amber-500/10 text-amber-100", icon: GitBranch, label: "Pipeline" },
  dashboard: { accent: "border-cyan-400/60 bg-cyan-500/10 text-cyan-100", icon: Waypoints, label: "Dashboard" },
};

export default function LineagePage() {
  const [assets, setAssets] = useState<DataAsset[]>([]);
  const [assetId, setAssetId] = useState("");
  const [lineage, setLineage] = useState<LineageData | null>(null);
  const [selectedNode, setSelectedNode] = useState<LineageNodeData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listAssets()
      .then((items) => {
        setAssets(items);
        if (items.length > 0) setAssetId(items[0].asset_id);
      })
      .catch((exc) => setError(exc.message));
  }, []);

  useEffect(() => {
    if (!assetId) return;
    setLoading(true);
    setError("");
    api
      .getLineage(assetId)
      .then((data) => {
        setLineage(data);
        const root = data.nodes.find((node) => node.id === data.root_id) || data.nodes[0];
        setSelectedNode(root ? toPanelNode(root) : null);
      })
      .catch((exc) => setError(exc.message))
      .finally(() => setLoading(false));
  }, [assetId]);

  const graph = useMemo(() => (lineage ? buildGraph(lineage) : { nodes: [], edges: [] }), [lineage]);

  const onNodeClick = useCallback((_event: unknown, node: Node<LineageNodeData>) => {
    setSelectedNode(node.data);
  }, []);

  return (
    <div>
      <PageHeader
        icon={GitBranch}
        title="Data Lineage"
        description="Explore ownership, columns, PII, quality checks, and upstream or downstream movement for each dataset."
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {assets.map((asset) => (
          <button
            key={asset.asset_id}
            onClick={() => setAssetId(asset.asset_id)}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
              assetId === asset.asset_id
                ? "bg-brand-600 text-white shadow-lg shadow-brand-500/25"
                : "border border-slate-600 text-slate-300 hover:border-brand-500"
            }`}
          >
            {asset.name}
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          <AlertTriangle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
        <AnimatedCard className="h-[680px] overflow-hidden p-0" delay={0.1}>
          {loading ? (
            <div className="flex h-full items-center justify-center text-sm text-slate-400">Loading lineage graph...</div>
          ) : graph.nodes.length > 0 ? (
            <ReactFlow
              nodes={graph.nodes}
              edges={graph.edges}
              nodeTypes={nodeTypes}
              onNodeClick={onNodeClick}
              fitView
              fitViewOptions={{ padding: 0.22 }}
              minZoom={0.35}
              maxZoom={1.4}
              proOptions={{ hideAttribution: true }}
            >
              <Background color="#475569" gap={22} />
              <Controls className="!border-slate-700 !bg-slate-900 !text-slate-100" />
              <MiniMap
                pannable
                zoomable
                className="!bg-slate-950"
                nodeColor={(node) => minimapColor(String(node.data?.type || ""))}
              />
            </ReactFlow>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-slate-400">
              Upload a dataset to create lineage connections.
            </div>
          )}
        </AnimatedCard>

        <AnimatedCard className="p-5" delay={0.15}>
          {selectedNode ? (
            <NodeDetails node={selectedNode} />
          ) : (
            <div className="py-10 text-center text-sm text-slate-400">Select a node to inspect metadata.</div>
          )}
        </AnimatedCard>
      </div>
    </div>
  );
}

function LineageNodeCard({ data, selected }: NodeProps<Node<LineageNodeData>>) {
  const style = TYPE_STYLES[data.type] || TYPE_STYLES.dataset;
  const Icon = style.icon;
  const status = typeof data.metadata.status === "string" ? data.metadata.status : undefined;

  return (
    <div
      className={`w-[210px] rounded-lg border px-4 py-3 shadow-xl backdrop-blur ${style.accent} ${
        selected ? "ring-2 ring-brand-300" : ""
      }`}
    >
      <Handle type="target" position={Position.Left} className="!border-slate-950 !bg-slate-200" />
      <div className="flex items-start gap-3">
        <div className="rounded-md bg-slate-950/50 p-2">
          <Icon className="h-4 w-4" />
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-white" title={data.label}>
            {data.label}
          </p>
          <div className="mt-1 flex flex-wrap gap-1.5">
            <span className="rounded bg-slate-950/45 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-300">
              {style.label}
            </span>
            {status && <span className={`badge badge-${status}`}>{status}</span>}
          </div>
        </div>
      </div>
      <Handle type="source" position={Position.Right} className="!border-slate-950 !bg-slate-200" />
    </div>
  );
}

function NodeDetails({ node }: { node: LineageNodeData }) {
  const style = TYPE_STYLES[node.type] || TYPE_STYLES.dataset;
  const entries = Object.entries(node.metadata || {}).filter(([, value]) => value !== null && value !== undefined && value !== "");

  return (
    <aside>
      <div className="mb-4">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{style.label}</p>
        <h3 className="mt-1 break-words text-lg font-semibold text-white">{node.label}</h3>
      </div>

      {entries.length > 0 ? (
        <div className="space-y-3">
          {entries.map(([key, value]) => (
            <div key={key} className="rounded-lg border border-slate-700/70 bg-slate-950/35 p-3">
              <p className="text-xs font-medium uppercase text-slate-500">{formatKey(key)}</p>
              <p className="mt-1 break-words text-sm text-slate-200">{formatValue(value)}</p>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-slate-400">No additional metadata is available for this node.</p>
      )}
    </aside>
  );
}

function buildGraph(lineage: LineageData): { nodes: Node<LineageNodeData>[]; edges: Edge[] } {
  const nodeMap = new Map(lineage.nodes.map((node) => [node.id, node]));
  const rootId = lineage.root_id;
  const incoming = new Set(lineage.edges.filter((edge) => edge.target === rootId).map((edge) => edge.source));
  const directOutgoing = new Set(lineage.edges.filter((edge) => edge.source === rootId).map((edge) => edge.target));
  const columns = lineage.nodes.filter((node) => node.type === "column");
  const pii = lineage.nodes.filter((node) => node.type === "pii");
  const quality = lineage.nodes.filter((node) => node.type === "quality");

  const positioned = lineage.nodes.map((node) => {
    const group = getNodeGroup(node.id, node.type, rootId, incoming, directOutgoing);
    const peers = lineage.nodes.filter((candidate) => getNodeGroup(candidate.id, candidate.type, rootId, incoming, directOutgoing) === group);
    const index = Math.max(peers.findIndex((candidate) => candidate.id === node.id), 0);
    const position = groupPosition(group, index, columns.length, pii.length, quality.length);
    return {
      id: node.id,
      type: "lineage",
      position,
      data: toPanelNode(node),
    };
  });

  const edges = lineage.edges
    .filter((edge) => nodeMap.has(edge.source) && nodeMap.has(edge.target))
    .map((edge, index) => ({
      id: `${edge.source}-${edge.relationship || "FLOWS_TO"}-${edge.target}-${index}`,
      source: edge.source,
      target: edge.target,
      label: edge.relationship || "FLOWS_TO",
      type: "smoothstep",
      animated: (edge.relationship || "FLOWS_TO") === "FLOWS_TO",
      markerEnd: { type: MarkerType.ArrowClosed, color: edgeColor(edge.relationship) },
      style: { stroke: edgeColor(edge.relationship), strokeWidth: 2 },
      labelStyle: { fill: "#cbd5e1", fontSize: 11, fontWeight: 600 },
      labelBgStyle: { fill: "#0f172a", fillOpacity: 0.9 },
    }));

  return { nodes: positioned, edges };
}

function getNodeGroup(id: string, type: string, rootId: string, incoming: Set<string>, directOutgoing: Set<string>) {
  if (id === rootId) return "root";
  if (incoming.has(id) || type === "organization" || type === "upload" || type === "source") return "upstream";
  if (type === "column") return "column";
  if (type === "pii") return "pii";
  if (type === "quality") return "quality";
  if (directOutgoing.has(id)) return "downstream";
  return "downstream";
}

function groupPosition(group: string, index: number, columnCount: number, piiCount: number, qualityCount: number) {
  const spacing = 118;
  if (group === "upstream") return { x: 0, y: index * spacing };
  if (group === "root") return { x: 330, y: 150 };
  if (group === "column") return { x: 660, y: index * spacing - Math.max(columnCount - 3, 0) * 18 };
  if (group === "pii") return { x: 980, y: index * spacing + 20 - Math.max(piiCount - 2, 0) * 20 };
  if (group === "quality") return { x: 980, y: 320 + index * spacing - Math.max(qualityCount - 2, 0) * 16 };
  return { x: 660, y: 420 + index * spacing };
}

function toPanelNode(node: LineageData["nodes"][number]): LineageNodeData {
  return {
    label: node.name,
    type: node.type,
    metadata: node.metadata || {},
  };
}

function edgeColor(relationship?: string) {
  switch (relationship) {
    case "OWNS":
      return "#38bdf8";
    case "HAS_COLUMN":
      return "#94a3b8";
    case "CONTAINS_PII":
      return "#fb7185";
    case "HAS_QUALITY":
      return "#34d399";
    default:
      return "#818cf8";
  }
}

function minimapColor(type: string) {
  switch (type) {
    case "pii":
      return "#fb7185";
    case "quality":
      return "#34d399";
    case "column":
      return "#94a3b8";
    case "organization":
      return "#38bdf8";
    default:
      return "#818cf8";
  }
}

function formatKey(key: string) {
  return key.replace(/_/g, " ");
}

function formatValue(value: unknown) {
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "object") return JSON.stringify(value, null, 2);
  return String(value);
}
