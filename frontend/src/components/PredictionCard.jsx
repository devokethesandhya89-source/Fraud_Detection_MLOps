import RiskBadge from "./RiskBadge";

export default function PredictionCard({ result }) {
  return (
    <section className="panel prediction-result">
      <div className="panel-heading"><div><span className="eyebrow">Model result</span><h2>Transaction assessment</h2></div><RiskBadge level={result.risk_level} /></div>
      <div className="result-grid">
        <div><span className="muted">Fraud probability</span><strong>{(result.probability * 100).toFixed(2)}%</strong></div>
        <div><span className="muted">Decision threshold</span><strong>{(result.threshold * 100).toFixed(1)}%</strong></div>
        <div><span className="muted">Decision</span><strong>{result.prediction ? "Flagged" : "Not flagged"}</strong></div>
      </div>
      <p className="muted">Model {result.model_version} · saved as transaction #{result.transaction_id}</p>
    </section>
  );
}