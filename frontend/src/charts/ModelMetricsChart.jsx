const names = ["precision", "recall", "f1", "pr_auc", "roc_auc"];

export default function ModelMetricsChart({ metrics }) {
  return <div className="metric-grid">{names.map((name) => {
    const value = Number(metrics[name]);
    return <div className="metric-item" key={name}>
      <span className="muted">{name.replace("_", " ").toUpperCase()}</span>
      <strong>{Number.isFinite(value) ? value.toFixed(3) : "—"}</strong>
      <div className="metric-track"><i style={{ width: `${Number.isFinite(value) ? Math.max(0, Math.min(100, value * 100)) : 0}%` }} /></div>
    </div>;
  })}</div>;
}