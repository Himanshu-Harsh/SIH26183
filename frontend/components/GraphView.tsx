"use client";

import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";

interface GraphNode {
  id: string;
  label: string;
  type: string;
}
interface GraphEdge {
  id: string;
  source: string;
  target: string;
  asset: string;
  amount: number;
  tx_hash: string;
  hop: number;
}

const TYPE_COLORS: Record<string, string> = {
  suspect_wallet: "#ef4444",
  wallet: "#64748b",
  exchange: "#3b82f6",
  VASP: "#8b5cf6",
  mixer: "#f97316",
  bridge: "#eab308",
  defi: "#22c55e",
  unknown_cluster: "#6b7280",
};

export default function GraphView({ nodes, edges, rootId }: { nodes: GraphNode[]; edges: GraphEdge[]; rootId: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const elements = [
      ...nodes.map((n) => ({
        data: {
          id: n.id,
          label: n.label.length > 14 ? `${n.label.slice(0, 6)}…${n.label.slice(-4)}` : n.label,
          type: n.id === rootId ? "suspect_wallet" : n.type,
        },
      })),
      ...edges.map((e) => ({
        data: {
          id: e.id,
          source: e.source,
          target: e.target,
          label: `${e.amount} ${e.asset}`,
          hop: e.hop,
        },
      })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: "node",
          style: {
            "background-color": (ele: any) => TYPE_COLORS[ele.data("type")] || "#64748b",
            label: "data(label)",
            color: "#e5e9f0",
            "font-size": 9,
            "text-valign": "bottom",
            "text-margin-y": 4,
            width: 28,
            height: 28,
            "border-width": 2,
            "border-color": "#0a1224",
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": "#3b5583",
            "target-arrow-color": "#3b5583",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(label)",
            "font-size": 7,
            color: "#93a4c3",
            "text-background-color": "#0a1224",
            "text-background-opacity": 0.7,
            "text-background-padding": "1px",
          },
        },
      ],
      layout: { name: "breadthfirst", roots: [rootId], directed: true, spacingFactor: 1.3, padding: 20 } as any,
      wheelSensitivity: 0.2,
    });

    cyRef.current = cy;
    return () => cy.destroy();
  }, [nodes, edges, rootId]);

  return (
    <div>
      <div ref={containerRef} style={{ width: "100%", height: "420px" }} className="rounded-lg bg-[#0a1224]" />
      <div className="flex flex-wrap gap-3 mt-3 text-xs">
        {Object.entries(TYPE_COLORS).map(([type, color]) => (
          <span key={type} className="flex items-center gap-1.5 text-slate-400">
            <span className="inline-block w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
            {type.replace("_", " ")}
          </span>
        ))}
      </div>
    </div>
  );
}
