export default function RiskBadge({ level }) {
  const value = (level || "unknown").toLowerCase();
  return <span className={`risk-badge risk-${value}`}>{value}</span>;
}