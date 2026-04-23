import BoundingBoxViewer from "./BoundingBoxViewer";
import RiskScoreCard from "./RiskScoreCard";

export default function ResultsDashboard({ result }) {
  return (
    <div className="results-grid">
      <BoundingBoxViewer result={result} />
      <RiskScoreCard result={result} />
    </div>
  );
}
