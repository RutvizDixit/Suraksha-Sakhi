import React, { useMemo, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Handle,
  Position,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

const COLUMN_X = {
  app: 20,
  permission: 250,
  data: 500,
  purpose: 750,
  third_party: 1000,
  retention: 1000,
};

const TYPE_LABELS = {
  app: "Application",
  permission: "Permission",
  data: "Data Collected",
  purpose: "Declared Purpose",
  third_party: "Recipient / SDK",
  retention: "Retention",
};

function PrivacyFlowNode({ data }) {
  return (
    <div className={`flow-node risk-${data.risk_level} type-${data.node_type}`}>
      <Handle type="target" position={Position.Left} style={{ background: "#00b2d6" }} />
      <div
        style={{
          fontSize: "0.66rem",
          fontWeight: 700,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          opacity: 0.78,
          marginBottom: "3px",
        }}
      >
        {TYPE_LABELS[data.node_type] || data.node_type}
      </div>
      <div style={{ fontSize: "0.83rem", fontWeight: 700, lineHeight: 1.25 }}>{data.label}</div>
      {data.detail && (
        <div style={{ fontSize: "0.7rem", opacity: 0.78, marginTop: "4px" }}>{data.detail}</div>
      )}
      <Handle type="source" position={Position.Right} style={{ background: "#1663ff" }} />
    </div>
  );
}

const nodeTypes = { privacyNode: PrivacyFlowNode };

export default function DataSharingMap({ graph }) {
  const [selectedNode, setSelectedNode] = useState(null);

  const { nodes, edges } = useMemo(() => {
    const grouped = {};
    for (const n of graph.nodes) {
      if (!grouped[n.node_type]) grouped[n.node_type] = [];
      grouped[n.node_type].push(n);
    }

    const rfNodes = [];
    for (const [type, list] of Object.entries(grouped)) {
      const x = COLUMN_X[type] ?? 400;
      const totalHeight = list.length * 105;
      const startY = Math.max(20, 220 - totalHeight / 2);
      list.forEach((n, idx) => {
        rfNodes.push({
          id: n.id,
          type: "privacyNode",
          position: { x, y: startY + idx * 108 },
          data: {
            label: n.label,
            node_type: n.node_type,
            risk_level: n.risk_level,
            detail: n.detail,
          },
        });
      });
    }

    const rfEdges = graph.edges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label,
      animated: e.animated,
      style: {
        stroke: e.animated ? "#dc2626" : "#64748b",
        strokeWidth: e.animated ? 2.2 : 1.5,
      },
      labelStyle: { fontSize: 10, fill: "#334155", fontWeight: 600 },
      labelBgStyle: { fill: "#ffffff", fillOpacity: 0.9 },
    }));

    return { nodes: rfNodes, edges: rfEdges };
  }, [graph]);

  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "10px",
          flexWrap: "wrap",
          gap: "8px",
        }}
      >
        <div style={{ fontSize: "0.84rem", color: "#475569" }}>
          Interactive Data-Sharing Map (React Flow): Trace permissions → collected data → purposes → external recipients.
          Animated red paths indicate elevated risk or ad-tech/mismatch flows.
        </div>
        {selectedNode && (
          <span className="badge badge-info">
            Selected: {selectedNode.label} ({selectedNode.detail || selectedNode.node_type})
          </span>
        )}
      </div>

      <div className="flow-wrapper">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.18 }}
          onNodeClick={(_, node) => setSelectedNode(node.data)}
        >
          <Background color="#cbd5e1" gap={18} />
          <Controls />
          <MiniMap
            nodeColor={(n) => {
              if (n.data?.risk_level === "high") return "#dc2626";
              if (n.data?.risk_level === "medium") return "#d97706";
              return "#1663ff";
            }}
          />
        </ReactFlow>
      </div>
    </div>
  );
}
