export default function FraudTrendChart({ items }) {
  const daily = new Map();
  for (const item of items) {
    const day = new Date(item.created_at).toLocaleDateString();
    const current = daily.get(day) || { total: 0, flagged: 0 };
    current.total += 1;
    current.flagged += item.prediction;
    daily.set(day, current);
  }
  const points = [...daily.entries()].slice(-10);
  const maximum = Math.max(1, ...points.map(([, value]) => value.total));
  return <div className="chart" role="img" aria-label="Predictions recorded per day">
    {points.map(([day, value]) => <div className="chart-column" key={day}>
      <div className="chart-bars"><i title={`${value.total} predictions`} style={{ height: `${(value.total / maximum) * 100}%` }} /><b title={`${value.flagged} flagged`} style={{ height: `${(value.flagged / maximum) * 100}%` }} /></div>
      <span>{day}</span><small>{value.total} total · {value.flagged} flagged</small>
    </div>)}
  </div>;
}