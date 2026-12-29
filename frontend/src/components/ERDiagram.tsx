"use client";

import { useMemo, useRef, useState } from "react";

type Attribute = {
  name: string;
  data_type: string;
  is_primary_key?: boolean;
  is_foreign_key?: boolean;
};

type Entity = {
  name: string;
  description?: string;
  attributes: Attribute[];
};

type Relationship = {
  from_entity: string;
  to_entity: string;
  cardinality?: string;
  uncertain?: boolean;
};

export function ERDiagram({
  entities,
  relationships,
}: {
  entities: Entity[];
  relationships: Relationship[];
}) {
  const [scale, setScale] = useState(1);
  const [offset, setOffset] = useState({ x: 20, y: 20 });
  const [selected, setSelected] = useState<string | null>(null);
  const [selectedRel, setSelectedRel] = useState<Relationship | null>(null);
  const drag = useRef<{ x: number; y: number } | null>(null);

  const layout = useMemo(() => {
    const cols = 3;
    return entities.map((entity, index) => ({
      entity,
      x: 40 + (index % cols) * 280,
      y: 40 + Math.floor(index / cols) * 260,
      w: 240,
      h: 56 + entity.attributes.length * 18,
    }));
  }, [entities]);

  const byName = Object.fromEntries(layout.map((item) => [item.entity.name, item]));

  function fit() {
    if (!layout.length) return;
    const maxX = Math.max(...layout.map((item) => item.x + item.w)) + 40;
    const maxY = Math.max(...layout.map((item) => item.y + item.h)) + 40;
    const next = Math.min(1.2, Math.max(0.45, Math.min(900 / maxX, 600 / maxY)));
    setScale(next);
    setOffset({ x: 16, y: 16 });
  }

  function exportSvg() {
    const svg = document.getElementById("caremodel-er");
    if (!svg) return;
    const blob = new Blob([svg.outerHTML], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "caremodel-er.svg";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="card overflow-hidden">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 px-4 py-3">
        <button className="btn-secondary" onClick={() => setScale((s) => Math.min(2, s + 0.1))}>Zoom in</button>
        <button className="btn-secondary" onClick={() => setScale((s) => Math.max(0.5, s - 0.1))}>Zoom out</button>
        <button className="btn-secondary" onClick={fit}>Fit to screen</button>
        <button className="btn-secondary" onClick={exportSvg}>Export SVG</button>
        <span className="text-xs text-slate-500">Drag to pan. Select an entity or relationship to inspect it.</span>
      </div>
      <div
        className="relative h-[640px] cursor-grab bg-slate-50"
        onMouseDown={(e) => {
          drag.current = { x: e.clientX - offset.x, y: e.clientY - offset.y };
        }}
        onMouseMove={(e) => {
          if (!drag.current) return;
          setOffset({ x: e.clientX - drag.current.x, y: e.clientY - drag.current.y });
        }}
        onMouseUp={() => {
          drag.current = null;
        }}
        onMouseLeave={() => {
          drag.current = null;
        }}
      >
        <svg id="caremodel-er" width="100%" height="100%">
          <g transform={`translate(${offset.x} ${offset.y}) scale(${scale})`}>
            {relationships.map((rel, idx) => {
              const from = byName[rel.from_entity];
              const to = byName[rel.to_entity];
              if (!from || !to) return null;
              const x1 = from.x + from.w / 2;
              const y1 = from.y + from.h / 2;
              const x2 = to.x + to.w / 2;
              const y2 = to.y + to.h / 2;
              return (
                <g key={idx} onClick={() => setSelectedRel(rel)} className="cursor-pointer">
                  <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={rel.uncertain ? "#b45309" : "#0f766e"} strokeWidth={2} />
                  <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 6} fontSize="11" fill="#334155">
                    {rel.cardinality || "one-to-many"}
                  </text>
                </g>
              );
            })}
            {layout.map((item) => (
              <g key={item.entity.name} onClick={() => setSelected(item.entity.name)} className="cursor-pointer">
                <rect
                  x={item.x}
                  y={item.y}
                  width={item.w}
                  height={item.h}
                  rx={10}
                  fill="white"
                  stroke={selected === item.entity.name ? "#0f766e" : "#cbd5e1"}
                  strokeWidth={selected === item.entity.name ? 2 : 1}
                />
                <rect x={item.x} y={item.y} width={item.w} height={32} rx={10} fill="#0f766e" />
                <text x={item.x + 12} y={item.y + 21} fill="white" fontSize="13" fontWeight={600}>
                  {item.entity.name}
                </text>
                {item.entity.attributes.map((attr, i) => (
                  <text key={attr.name} x={item.x + 12} y={item.y + 50 + i * 18} fontSize="11" fill="#334155">
                    {attr.is_primary_key ? "PK " : attr.is_foreign_key ? "FK " : ""}
                    {attr.name}: {attr.data_type}
                  </text>
                ))}
              </g>
            ))}
          </g>
        </svg>
      </div>
      <div className="border-t border-slate-200 px-4 py-3 text-sm text-slate-600">
        {selected && <div>Selected entity: {selected}. {entities.find((e) => e.name === selected)?.description}</div>}
        {selectedRel && (
          <div>
            Relationship: {selectedRel.from_entity} → {selectedRel.to_entity} ({selectedRel.cardinality})
            {selectedRel.uncertain ? " — marked uncertain" : ""}
          </div>
        )}
        {!selected && !selectedRel && <div>Diagram generated from the structured model, not an AI image.</div>}
      </div>
    </div>
  );
}
