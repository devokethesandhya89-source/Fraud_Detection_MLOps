export default function Navbar({ title, onNavigate }) {
  return (
    <header className="topbar">
      <div><span className="eyebrow">RISK OPERATIONS / 2026</span><h1>{title}</h1></div>
      <button className="button button-primary" onClick={() => onNavigate("predict")}>＋ New assessment</button>
    </header>
  );
}