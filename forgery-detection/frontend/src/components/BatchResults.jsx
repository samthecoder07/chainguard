import { useMemo, useState } from "react";

export default function BatchResults({ results, onSelect }) {
  const [filter, setFilter] = useState("All");

  const filtered = useMemo(() => {
    const sorted = [...results].sort((a, b) => b.confidence - a.confidence);
    if (filter === "All") return sorted;
    return sorted.filter((item) => item.risk_score === filter.toUpperCase());
  }, [filter, results]);

  const exportCsv = () => {
    const lines = ["filename,risk_score,confidence"];
    filtered.forEach((item) => {
      lines.push(`${item.filename},${item.risk_score},${item.confidence}`);
    });
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", "batch_results.csv");
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return (
    <section className="panel batch-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Portfolio View</p>
          <h2>Batch Results</h2>
          <p className="batch-subcopy">Sort through reviewed documents and open any row for detailed inspection.</p>
        </div>
        <div className="batch-actions">
          <div className="filter-group">
            <label>Filter</label>
            <div className="filter-pills">
              {["All", "High", "Medium", "Low"].map((option) => (
                <button
                  key={option}
                  type="button"
                  className={filter === option ? "filter-pill active" : "filter-pill"}
                  onClick={() => setFilter(option)}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>
          <button type="button" onClick={exportCsv}>
            Export CSV
          </button>
        </div>
      </div>

      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Filename</th>
              <th>Risk</th>
              <th>Confidence</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((item) => (
              <tr key={item.id} onClick={() => onSelect(item)}>
                <td>{item.filename}</td>
                <td>
                  <span className={`table-risk ${item.risk_score.toLowerCase()}`}>{item.risk_score}</span>
                </td>
                <td>{(item.confidence * 100).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
