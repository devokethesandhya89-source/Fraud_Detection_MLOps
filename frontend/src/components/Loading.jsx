export default function Loading({ label = "Loading live data…" }) {
  return <div className="state-message"><span className="spinner" />{label}</div>;
}