const links = [
  ["overview", "Overview", "01"],
  ["predict", "Fraud prediction", "02"],
  ["transactions", "Transactions", "03"],
  ["analytics", "Analytics", "04"],
  ["monitoring", "Monitoring", "05"],
  ["model", "Model management", "06"],
];

export default function Sidebar({ page, onNavigate }) {
  const analyticsLinks = [
    ["overview", "Dashboard"],
    ["transactions", "Transactions"],
    ["monitoring", "Alerts"],
    ["analytics", "Reports"],
  ];
  const visibleLinks = page === "analytics" ? analyticsLinks : links;
  return (
    <aside className="sidebar">
      <a className="brand" href="#" onClick={(event) => { event.preventDefault(); onNavigate("overview"); }}>
        <span className="brand-mark">F</span><span>Fraud Suite<small>Detection System</small></span>
      </a>
      <span className="eyebrow nav-label">WORKSPACE</span>
      <nav>{visibleLinks.map(([id, label, number]) =>
        <button key={id} className={`nav-link ${page === id ? "active" : ""}`} onClick={() => onNavigate(id)}>
          {number && <span className="nav-number">{number}</span>}{label}
        </button>
      )}</nav>
      <div className="sidebar-footer">
        <span className="live-dot" />
        {page === "analytics" ? <span><strong>System Online</strong><small>ML Model Active</small></span> : "Live API data"}
      </div>
    </aside>
  );
}