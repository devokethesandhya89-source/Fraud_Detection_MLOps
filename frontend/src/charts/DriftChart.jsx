export default function DriftChart({ features }) {
  return <div className="drift-list">
    {Object.entries(features).map(([name, value]) => <div className="drift-row" key={name}>
      <span>{name}</span><strong>PSI {Number(value.psi).toFixed(3)}</strong>
      <div className="drift-track"><i className={`drift-fill risk-${value.status}`} style={{ width: `${Math.min(100, Number(value.psi) * 100)}%` }} /></div>
    </div>)}
  </div>;
}