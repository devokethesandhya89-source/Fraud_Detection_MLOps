export default function StatCard({ label, value, note, accent = "blue" }) {
  return (
    <article className={`stat-card accent-${accent}`}>
      <span className="eyebrow">{label}</span>
      <strong>{value}</strong>
      <span className="muted">{note}</span>
    </article>
  );
}