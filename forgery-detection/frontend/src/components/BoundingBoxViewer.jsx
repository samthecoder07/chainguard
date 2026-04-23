import { useMemo, useState } from "react";

const COLOR_MAP = {
  "AI Generated Document Suspected": "#ff5d73",
  "Partial AI Edit Detected": "#ffb347",
  "Possible Pasted Region": "#28c76f",
  "Duplicate Signature/Seal": "#00c2ff",
  "Layout Inconsistency Detected": "#7a5cff",
  "Font Inconsistency": "#f96d00",
  "Irregular Spacing": "#ffd166",
  "Noise Inconsistency - Possible Splice": "#ef476f",
  "ELA Anomaly Detected": "#06d6a0",
  "Color/Illumination Inconsistency": "#118ab2",
};

export default function BoundingBoxViewer({ result }) {
  const [showBoxes, setShowBoxes] = useState(true);
  const [zoom, setZoom] = useState(1);
  const [activeIndex, setActiveIndex] = useState(0);
  const groupedEvidence = useMemo(() => {
    if (!result?.bounding_boxes) {
      return [];
    }
    const groups = [];
    const lookup = new Map();
    result.bounding_boxes.forEach((box, index) => {
      const key = `${box.stage}|${box.label}`;
      if (!lookup.has(key)) {
        const group = {
          key,
          label: box.label,
          stage: box.stage,
          color: COLOR_MAP[box.label] || "#ff5d73",
          items: [],
        };
        lookup.set(key, group);
        groups.push(group);
      }
      lookup.get(key).items.push({ ...box, index });
    });
    return groups;
  }, [result]);
  const [expandedGroupKey, setExpandedGroupKey] = useState(null);

  const openGroupKey = expandedGroupKey ?? groupedEvidence[0]?.key ?? null;

  if (!result) {
    return (
      <section className="panel viewer-panel">
        <div className="empty-state">Annotated image will appear here after analysis.</div>
      </section>
    );
  }

  return (
    <section className="panel viewer-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Inspection</p>
          <h2>Bounding Box Viewer</h2>
        </div>
        <div className="viewer-controls">
          <button type="button" onClick={() => setZoom((value) => Math.max(0.7, value - 0.1))}>
            -
          </button>
          <span>{Math.round(zoom * 100)}%</span>
          <button type="button" onClick={() => setZoom((value) => Math.min(2.5, value + 0.1))}>
            +
          </button>
          <button type="button" onClick={() => setShowBoxes((value) => !value)}>
            {showBoxes ? "Hide Boxes" : "Show Boxes"}
          </button>
        </div>
      </div>

      <div className="viewer-summary">
        <div className="viewer-stat">
          <strong>{result.filename}</strong>
          <span>active document</span>
        </div>
        <div className="viewer-stat">
          <strong>{result.bounding_boxes.length}</strong>
          <span>flagged regions</span>
        </div>
        <div className="viewer-stat">
          <strong>{showBoxes ? "Visible" : "Hidden"}</strong>
          <span>overlay state</span>
        </div>
      </div>

      <div className="viewer-layout">
        <div className="viewer-canvas">
          <div className="image-frame" style={{ transform: `scale(${zoom})` }}>
            <img src={`http://localhost:8000${result.annotated_image_path}`} alt={result.filename} />
            {showBoxes &&
              result.bounding_boxes.map((box, index) => (
                <button
                  key={`${box.label}-${index}`}
                  type="button"
                  className={`bounding-box ${activeIndex === index ? "active" : ""}`}
                  style={{
                    left: `${(box.x / 2480) * 100}%`,
                    top: `${(box.y / 3508) * 100}%`,
                    width: `${(box.w / 2480) * 100}%`,
                    height: `${(box.h / 3508) * 100}%`,
                    borderColor: COLOR_MAP[box.label] || "#ff5d73",
                  }}
                  title={`${box.label} | Stage ${box.stage}`}
                  onMouseEnter={() => setActiveIndex(index)}
                  onFocus={() => setActiveIndex(index)}
                  onClick={() => setActiveIndex(index)}
                >
                  <span>{index + 1}</span>
                </button>
              ))}
          </div>
        </div>

        <aside className="evidence-panel">
          <div className="evidence-header">
            <strong>Evidence Log</strong>
            <span>{result.bounding_boxes.length} items</span>
          </div>
          <div className="evidence-list">
            {result.bounding_boxes.length > 0 ? (
              groupedEvidence.map((group) => (
                <div key={group.key} className="evidence-group">
                  <button
                    type="button"
                    className={`evidence-group-header ${openGroupKey === group.key ? "active" : ""}`}
                    onClick={() => setExpandedGroupKey(openGroupKey === group.key ? null : group.key)}
                  >
                    <span className="evidence-group-dot" style={{ backgroundColor: group.color }} />
                    <div className="evidence-group-copy">
                      <strong>{group.label}</strong>
                      <span>{`Stage ${group.stage} | ${group.items.length} regions`}</span>
                    </div>
                  </button>

                  {openGroupKey === group.key ? (
                    <div className="evidence-group-items">
                      {group.items.map((item) => (
                        <button
                          key={`${item.stage}-${item.index}`}
                          type="button"
                          className={`evidence-item ${activeIndex === item.index ? "active" : ""}`}
                          onClick={() => setActiveIndex(item.index)}
                        >
                          <span className="evidence-badge" style={{ backgroundColor: group.color }}>
                            {item.index + 1}
                          </span>
                          <div className="evidence-copy">
                            <strong>{item.label}</strong>
                            <span>{`${item.w} x ${item.h} px`}</span>
                          </div>
                        </button>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))
            ) : (
              <div className="empty-state">No evidence regions were generated for this document.</div>
            )}
          </div>
        </aside>
      </div>
    </section>
  );
}
