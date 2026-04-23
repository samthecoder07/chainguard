import { downloadReportUrl } from "../services/api";

export default function RiskScoreCard({ result }) {
  if (!result) {
    return (
      <section className="panel risk-panel">
        <div className="empty-state">Risk score and stage breakdown will appear here.</div>
      </section>
    );
  }

  const verdict = result.risk_score === "LOW" ? "ORIGINAL" : "FAKE";
  const verdictTone = verdict === "ORIGINAL" ? "low" : "high";
  const verdictDetail =
    verdict === "ORIGINAL"
      ? "Low forgery risk detected for this document."
      : "Forgery indicators detected in this document.";

  return (
    <section className="panel risk-panel">
      <p className="eyebrow">Decision</p>
      <h2>Original / Fake Result</h2>
      <div className={`risk-chip ${verdictTone}`}>{verdict}</div>
      <p className="confidence-text">{verdictDetail}</p>
      <div className="verdict-divider" />
      <h3 className="secondary-heading">Risk Score</h3>
      <div className={`risk-chip ${result.risk_score.toLowerCase()}`}>{result.risk_score}</div>
      <p className="confidence-text">Confidence: {(result.confidence * 100).toFixed(1)}%</p>
      <div className="risk-meta">
        <div className="risk-meta-item">
          <strong>{result.flagged_stages.length}</strong>
          <span>flagged stages</span>
        </div>
        <div className="risk-meta-item">
          <strong>{result.bounding_boxes.length}</strong>
          <span>regions found</span>
        </div>
      </div>
      <div className="stage-list">
        {result.flagged_stages.length > 0 ? (
          result.flagged_stages.map((stage) => (
            <div key={stage.key} className="stage-item">
              <div className="stage-copy">
                <strong>{stage.name}</strong>
                <small>{`Weight ${(stage.weight * 100).toFixed(0)}%`}</small>
              </div>
              <span>{(stage.confidence * 100).toFixed(1)}%</span>
            </div>
          ))
        ) : (
          <p>No stages flagged this document.</p>
        )}
      </div>
      <a className="primary-button" href={downloadReportUrl(result.id)} target="_blank" rel="noreferrer">
        Download Report
      </a>
    </section>
  );
}
