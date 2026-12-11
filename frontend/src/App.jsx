import { useCallback, useEffect, useState } from "react";
import Sidebar from "./components/Sidebar";
import Navbar from "./components/Navbar";
import Loading from "./components/Loading";
import ErrorMessage from "./components/ErrorMessage";
import PredictionCard from "./components/PredictionCard";
import RiskBadge from "./components/RiskBadge";
import StatCard from "./components/StatCard";
import { getAnalytics } from "./api/analyticsApi";
import { getModel, getRetrainingStatus, retrainModel } from "./api/modelApi";
import { getMonitoring } from "./api/monitoringApi";
import { predictTransaction } from "./api/predictionApi";
import { getTransactions } from "./api/transactionApi";
import DriftChart from "./charts/DriftChart";

const titles = {
  overview: "Operations overview",
  predict: "Fraud prediction",
  transactions: "Transaction history",
  analytics: "Risk analytics",
  monitoring: "Model monitoring",
  model: "Model management",
};

function useResource(loader, dependencies = []) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });
  const refresh = useCallback(async () => {
    setState((current) => ({ ...current, loading: true, error: "" }));
    try {
      const data = await loader();
      setState({ data, loading: false, error: "" });
    } catch (error) {
      setState((current) => ({ ...current, loading: false, error: error.message }));
    }
  // The page/filter dependencies intentionally trigger a fresh API read.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, dependencies);
  useEffect(() => { refresh(); }, [refresh]);
  return { ...state, refresh };
}

function DataState({ resource, children }) {
  if (resource.loading && !resource.data) return <Loading />;
  if (resource.error && !resource.data) return <ErrorMessage message={resource.error} onRetry={resource.refresh} />;
  if (!resource.data) return <p className="empty-state">No data is available yet.</p>;
  return <>{resource.error && <ErrorMessage message={resource.error} onRetry={resource.refresh} />}{children(resource.data)}</>;
}

function Overview({ navigate, onSaved, historyVersion }) {
  const analytics = useResource(getAnalytics, [historyVersion]);
  const model = useResource(getModel);
  const history = useResource(() => getTransactions({ limit: 6 }), [historyVersion]);
  return (
    <div className="page-stack">
      <section className="hero-layout">
        <div className="hero-copy">
          <span className="hero-kicker">MACHINE LEARNING</span>
          <h2>Fraud <span>Detection</span> System</h2>
          <p className="hero-lead">Real-time transaction risk analysis powered by a model trained and evaluated on PaySim data.</p>
          <DataState resource={model}>{(data) => data.loaded && data.metrics ? <>
            <div className="hero-metrics">
              {[["Recall", data.metrics.recall], ["F1 score", data.metrics.f1], ["Precision", data.metrics.precision]].map(([label, value]) =>
                <div className="hero-metric" key={label}><strong>{(Number(value) * 100).toFixed(2)}%</strong><span>{label}</span></div>)}
            </div>
            <p className="hero-metric-note">Held-out test set · {data.metrics.confusion_matrix?.flat().reduce((sum, value) => sum + value, 0).toLocaleString() || "—"} transactions</p>
          </> : <p className="hero-metric-note">{data.loaded ? "Evaluation metrics were not reported." : "Train a model to show verified evaluation metrics."}</p>}</DataState>
          <div className="hero-links">
            <button onClick={() => navigate("overview")}>Dashboard</button><span>•</span>
            <button onClick={() => navigate("transactions")}>Transactions</button><span>•</span>
            <button onClick={() => navigate("monitoring")}>Monitoring</button><span>•</span>
            <button onClick={() => navigate("analytics")}>Reports</button><span>•</span>
            <button onClick={() => navigate("predict")}>New assessment</button><span>•</span>
            <button onClick={() => navigate("model")}>Model management</button>
          </div>
        </div>
        <section className="workspace-preview">
          <div className="workspace-heading"><div><span className="eyebrow">RISK WORKSPACE</span><h2>Transaction analysis</h2></div><span className="live-pill"><i className="live-dot" />Live model</span></div>
          <PredictPage onSaved={onSaved} compact />
        </section>
      </section>
      <DataState resource={analytics}>{(data) => <div className="stats-grid">
        <StatCard label="Predictions recorded" value={data.total_predictions.toLocaleString()} note={data.available ? "Stored in local transaction history" : "No predictions have been recorded"} />
        <StatCard label="Flagged transactions" value={data.flagged_predictions.toLocaleString()} note="Model decisions above the active threshold" accent="red" />
        <StatCard label="Flag rate" value={data.available ? `${(data.flagged_rate * 100).toFixed(2)}%` : "—"} note={data.available ? "Of recorded predictions" : "Awaiting prediction data"} accent="amber" />
        <StatCard label="Active model" value={model.data?.loaded ? model.data.model_name : "Not trained"} note={model.data?.model_version || "Train a model to enable predictions"} accent="green" />
      </div>}</DataState>
      <div className="content-grid">
        <section className="panel">
          <div className="panel-heading"><div><span className="eyebrow">RECENT ACTIVITY</span><h2>Latest assessments</h2></div><button className="text-button" onClick={() => navigate("transactions")}>View history →</button></div>
          <DataState resource={history}>{(data) => data.items.length ? <TransactionTable items={data.items} compact /> : <p className="empty-state">No predictions recorded. Run an assessment to get started.</p>}</DataState>
        </section>
        <section className="panel model-panel">
          <span className="eyebrow">DEPLOYED MODEL</span>
          <DataState resource={model}>{(data) => data.loaded ? <>
            <div className="model-icon">◎</div><h2>{data.model_name}</h2><p className="muted">Version {data.model_version}</p>
            <div className="model-detail"><span>Decision threshold</span><strong>{(data.threshold * 100).toFixed(1)}%</strong></div>
            <div className="model-detail"><span>Test PR-AUC</span><strong>{data.metrics?.pr_auc != null ? data.metrics.pr_auc.toFixed(3) : "Not reported"}</strong></div>
          </> : <><h2>Model not available</h2><p className="muted">Train with the provided PaySim dataset before requesting predictions.</p><button className="button button-primary" onClick={() => navigate("model")}>Model management</button></>}</DataState>
        </section>
      </div>
    </div>
  );
}

function PredictPage({ onSaved, compact = false }) {
  const model = useResource(getModel);
  const [form, setForm] = useState({
    step: "", type: "TRANSFER", amount: "", nameOrig: "", oldbalanceOrg: "",
    newbalanceOrig: "", nameDest: "", oldbalanceDest: "", newbalanceDest: "",
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const update = (event) => setForm({ ...form, [event.target.name]: event.target.value });
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError(""); setResult(null);
    try {
      const numeric = ["step", "amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"];
      const transaction = Object.fromEntries(Object.entries(form).map(([key, value]) =>
        [key, numeric.includes(key) ? Number(value) : value]));
      const prediction = await predictTransaction(transaction);
      setResult(prediction);
      onSaved();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }
  const fields = [
    ["step", "Simulation step", "number"], ["amount", "Transaction amount", "number"],
    ["oldbalanceOrg", "Origin balance before", "number"], ["newbalanceOrig", "Origin balance after", "number"],
    ["oldbalanceDest", "Destination balance before", "number"], ["newbalanceDest", "Destination balance after", "number"],
    ["nameOrig", "Origin account (optional)", "text"], ["nameDest", "Destination account (optional)", "text"],
  ];
  const formCard = <section className={`panel assessment-form ${compact ? "compact-form" : ""}`}><div className="panel-heading"><div><span className="eyebrow">PAYSIM INPUTS</span><h2>{compact ? "Transaction details" : "Assess a transaction"}</h2>{!compact && <p className="muted">Enter transaction details to score with the currently deployed model.</p>}</div></div>
      <form onSubmit={submit}>
        <label className="field"><span>Transaction type</span><select name="type" value={form.type} onChange={update}>{["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"].map((type) => <option key={type}>{type}</option>)}</select></label>
        <div className="form-grid">{fields.filter(([name]) => !compact || !name.startsWith("name")).map(([name, label, type]) => <label className="field" key={name}><span>{label}</span><input required={!name.startsWith("name")} min={type === "number" ? "0" : undefined} step="any" type={type} name={name} value={form[name]} onChange={update} /></label>)}</div>
        <ErrorMessage message={error} />
        <button className="button button-primary analyze-button" disabled={busy || !model.data?.loaded}>{busy ? "Scoring transaction…" : "Analyze transaction"}</button>
        {!model.loading && !model.data?.loaded && <p className="muted form-hint">A trained production model is required to score transactions.</p>}
      </form>
    </section>;
  if (compact) return <div className="assessment-workspace">
    {formCard}
    {result ? <PredictionCard result={result} /> : <section className="panel result-placeholder">
      <span className="eyebrow">PREDICTION RESULT</span>
      <div className="result-empty-icon">✓</div>
      <h3>Awaiting transaction</h3>
      <p className="muted">Submit transaction details to see its fraud probability and risk level.</p>
      {model.data?.loaded && <div className="model-detail"><span>Decision threshold</span><strong>{(model.data.threshold * 100).toFixed(1)}%</strong></div>}
      <div className="alert-preview"><span className="live-dot" />Model service ready</div>
    </section>}
  </div>;
  return <div className="page-stack narrow">{formCard}{result && <PredictionCard result={result} />}</div>;
}

function TransactionTable({ items, compact = false }) {
  return <div className="table-scroll"><table><thead><tr><th>Transaction</th><th>Time</th><th>Amount</th><th>Probability</th><th>Decision</th><th>Risk</th></tr></thead>
    <tbody>{items.map((item) => <tr key={item.id}><td className="mono">#{item.id}</td><td>{new Date(item.created_at).toLocaleString()}</td><td>{Number(item.request_data.amount).toLocaleString(undefined, { maximumFractionDigits: 2 })}</td><td>{(item.probability * 100).toFixed(2)}%</td><td><span className={item.prediction ? "decision-fraud" : "decision-clear"}>{item.prediction ? "Flagged" : "Clear"}</span></td><td><RiskBadge level={item.risk_level} /></td></tr>)}</tbody></table>
    {compact && items.length === 0 && <p className="empty-state">No recorded predictions yet.</p>}</div>;
}

function TransactionsPage() {
  const [filter, setFilter] = useState("");
  const resource = useResource(() => getTransactions({ limit: 100, ...(filter ? { prediction: filter } : {}) }), [filter]);
  return <section className="panel"><div className="panel-heading"><div><span className="eyebrow">PREDICTION LOG</span><h2>Transaction history</h2></div>
    <select className="filter-select" value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">All decisions</option><option value="1">Flagged only</option><option value="0">Clear only</option></select></div>
    <DataState resource={resource}>{(data) => data.items.length ? <><TransactionTable items={data.items} /><p className="muted table-count">Showing {data.items.length} of {data.total} recorded assessments.</p></> : <p className="empty-state">No transactions match this filter.</p>}</DataState>
  </section>;
}

function AnalyticsPage() {
  const analytics = useResource(getAnalytics);
  const transactions = useResource(() => getTransactions({ limit: 100 }));
  return <div className="analytics-page">
    <header className="analytics-title">
      <h2>Analytics Overview</h2>
      <p>Summary calculated from saved model predictions.</p>
    </header>
    <DataState resource={analytics}>{(summary) => <DataState resource={transactions}>{(history) => {
      const items = history.items || [];
      const types = ["CASH_OUT", "DEBIT", "TRANSFER", "CASH_IN", "PAYMENT"];
      const colors = ["#2865ed", "#12b886", "#f5a000", "#8b5cf6", "#14b8a6"];
      const typeCounts = types.map((type) => items.filter((item) => item.request_data?.type === type).length);
      const typeTotal = typeCounts.reduce((total, count) => total + count, 0);
      const fraudCount = items.filter((item) => Boolean(item.prediction)).length;
      const legitimateCount = Math.max(0, items.length - fraudCount);
      const distributionMax = Math.max(1, legitimateCount, fraudCount);
      const distributionTicks = distributionMax <= 4
        ? Array.from({ length: distributionMax + 1 }, (_, index) => distributionMax - index)
        : Array.from({ length: 5 }, (_, index) => Math.round(distributionMax * (4 - index) / 4));
      const probabilities = items.map((item) => Number(item.probability)).filter(Number.isFinite);
      const peak = Math.max(0, ...probabilities);
      const points = probabilities.slice().reverse();
      const chartPoints = points.map((value, index) => {
        const x = points.length < 2 ? 50 : 8 + (index / (points.length - 1)) * 84;
        const y = 86 - value * 70;
        return `${x},${Math.max(10, Math.min(86, y))}`;
      }).join(" ");
      const donut = typeTotal
        ? `conic-gradient(${types.map((type, index) => {
          const start = typeCounts.slice(0, index).reduce((total, count) => total + count, 0) / typeTotal * 100;
          const end = start + typeCounts[index] / typeTotal * 100;
          return `${colors[index]} ${start}% ${end}%`;
        }).join(", ")})`
        : "conic-gradient(#e9eef7 0% 100%)";

      return <>
        <div className="analytics-cards">
          <section className="analytics-card type-card">
            <div className="analytics-card-heading"><span className="analytics-icon">◷</span><div><h3>Transaction Type Analysis</h3><p>Saved transaction mix</p></div></div>
            <div className="donut-chart" style={{ background: donut }} role="img" aria-label="Transaction type mix">
              <span>{typeTotal || ""}</span>
            </div>
            <div className="donut-legend">{types.slice(0, 3).map((type, index) =>
              <span key={type}><i style={{ background: colors[index] }} />{type}</span>)}</div>
          </section>
          <section className="analytics-card distribution-card">
            <div className="analytics-card-heading"><span className="analytics-icon">▥</span><div><h3>Prediction Distribution</h3><p>Fraud vs legitimate results</p></div></div>
            <div className="distribution-chart" role="img" aria-label={`${legitimateCount} legitimate and ${fraudCount} fraud transactions`}>
              <div className="distribution-axis">{distributionTicks.map((tick, index) => <span key={`${index}-${tick}`}>{tick}</span>)}</div>
              <div className="distribution-bars">
                {[["Legitimate", legitimateCount, "#20c466"], ["Fraud", fraudCount, "#cbd3df"]].map(([label, count, color]) =>
                  <div className="distribution-column" key={label}>
                    <div className="distribution-track"><i style={{ height: `${Math.max(count ? 8 : 0, count / distributionMax * 100)}%`, background: color }} /></div>
                    <span>{label}</span>
                  </div>)}
              </div>
            </div>
            <div className="distribution-legend"><i />Transactions</div>
          </section>
          <section className="analytics-card fraud-type-card">
            <div className="analytics-card-heading"><span className="analytics-icon">▣</span><div><h3>Fraud by Transaction Type</h3><p>Fraud counts grouped by transaction type</p></div></div>
            {fraudCount ? <div className="fraud-type-list">{types.map((type, index) => {
              const count = items.filter((item) => item.request_data?.type === type && Boolean(item.prediction)).length;
              return count ? <div key={type}><span>{type}</span><strong style={{ color: colors[index] }}>{count}</strong></div> : null;
            })}</div> : <div className="analytics-empty"><span>📉</span><strong>No fraud-by-type data</strong></div>}
          </section>
        </div>
        <section className="analytics-card trend-card">
          <div className="analytics-card-heading"><span className="analytics-icon">▰</span><div><h3>Fraud Probability Trend</h3><p>Saved backend history</p></div></div>
          <div className="trend-stats">
            <div><span>PREDICTIONS</span><strong>{Number(summary.total_predictions || 0).toLocaleString()}</strong></div>
            <div><span>PEAK</span><strong>{(peak * 100).toFixed(2)}%</strong></div>
          </div>
          <div className="trend-chart" role="img" aria-label="Fraud probability trend">
            {[100, 75, 50, 25, 0].map((tick) => <div className="trend-gridline" key={tick}><span>{tick}%</span></div>)}
            {points.length > 0 && <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
              {points.length > 1 && <polyline points={chartPoints} />}
              {points.map((value, index) => {
                const x = points.length < 2 ? 50 : 8 + (index / (points.length - 1)) * 84;
                const y = Math.max(10, Math.min(86, 86 - value * 70));
                return <circle key={`${index}-${value}`} cx={x} cy={y} r="1.3" />;
              })}
            </svg>}
          </div>
        </section>
      </>;
    }}</DataState>}</DataState>
  </div>;
}

function MonitoringPage() {
  const resource = useResource(getMonitoring);
  return <DataState resource={resource}>{(data) => <div className="page-stack">
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">INPUT FEATURE HEALTH</span><h2>Data drift</h2></div></div>
      {data.data_drift.available ? <><p className="muted">Compared {data.data_drift.sample_size} recent predictions with the configured real-data reference sample.</p>
        <DriftChart features={data.data_drift.features || {}} />
        {!Object.keys(data.data_drift.features || {}).length && <p className="empty-state">No comparable numeric features found.</p>}
      </> : <p className="empty-state">{data.data_drift.reason || "Reference data is unavailable."} Monitoring will not invent a baseline.</p>}
    </section>
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">PREDICTION BEHAVIOR</span><h2>Prediction drift</h2></div><span className="muted">{data.prediction_drift.sample_size} recent records</span></div>
      {data.prediction_drift.predicted_fraud_rate == null ? <p className="empty-state">Prediction drift becomes available after transactions have been scored.</p> :
        <div className="drift-summary"><strong>{(data.prediction_drift.predicted_fraud_rate * 100).toFixed(2)}%</strong><span className="muted">fraud decision rate in recent predictions</span><p>{data.prediction_drift.status}</p></div>}
    </section>
  </div>}</DataState>;
}

function ModelPage() {
  const model = useResource(getModel);
  const status = useResource(getRetrainingStatus);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [rollbackBusy, setRollbackBusy] = useState(false);
  async function runRetraining() {
    setBusy(true); setError(""); setMessage("");
    try {
      await retrainModel(300000);
      setMessage("Retraining was queued. Status updates automatically.");
      status.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  async function runRollback() {
    setRollbackBusy(true); setError(""); setMessage("");
    try {
      const result = await rollbackModel();
      setMessage(`Rolled back to ${result.model_version}.`);
      model.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setRollbackBusy(false); }
  }
  useEffect(() => {
    const timer = window.setInterval(() => { status.refresh(); model.refresh(); }, 5000);
    return () => window.clearInterval(timer);
  }, [status.refresh, model.refresh]);
  return <div className="page-stack">
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">PRODUCTION MODEL</span><h2>Deployment status</h2></div><span className={`status-pill ${model.data?.loaded ? "status-online" : "status-offline"}`}>{model.data?.loaded ? "Model ready" : "Unavailable"}</span></div>
      <DataState resource={model}>{(data) => data.loaded ? <div className="model-overview"><div><span className="muted">Algorithm</span><strong>{data.model_name}</strong></div><div><span className="muted">Version</span><strong>{data.model_version}</strong></div><div><span className="muted">Threshold</span><strong>{(data.threshold * 100).toFixed(1)}%</strong></div><div><span className="muted">Test PR-AUC</span><strong>{data.metrics?.pr_auc?.toFixed(3) ?? "—"}</strong></div></div> : <p className="empty-state">{data.error || "Run model training to create a validated production artifact."}</p>}</DataState>
    </section>
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">CONTROLLED RETRAINING</span><h2>Candidate model workflow</h2></div></div>
      <p className="muted">Retraining must be enabled by the operator. A candidate is promoted only after the configured held-out metric checks pass.</p>
      <div className="retrain-controls"><button className="button button-primary" disabled={busy || status.data?.status === "running"} onClick={runRetraining}>{busy ? "Queueing…" : "Start retraining"}</button><span className="status-pill">{status.data?.status || "Checking status…"}</span></div>
      <button className="button button-muted" disabled={rollbackBusy || status.data?.status === "running"} onClick={runRollback}>{rollbackBusy ? "Rolling back…" : "Rollback to previous model"}</button>
      {status.data?.error && <ErrorMessage message={status.data.error} />}
      {message && <p className="success-message">{message}</p>}
      {error && <ErrorMessage message={error} />}
    </section>
  </div>;
}

export default function App() {
  const [page, setPage] = useState("analytics");
  const [historyVersion, setHistoryVersion] = useState(0);
  const onSaved = () => setHistoryVersion((version) => version + 1);
  const content = {
    overview: <Overview navigate={setPage} onSaved={onSaved} historyVersion={historyVersion} />,
    predict: <PredictPage onSaved={onSaved} />,
    transactions: <TransactionsPage key={historyVersion} />,
    analytics: <AnalyticsPage key={historyVersion} />,
    monitoring: <MonitoringPage key={historyVersion} />,
    model: <ModelPage />,
  }[page];
  return <div className={`app-shell ${page === "analytics" ? "analytics-shell" : ""}`}>
    <Sidebar page={page} onNavigate={setPage} />
    <main className="main-area">{page !== "overview" && page !== "analytics" && <Navbar title={titles[page]} onNavigate={setPage} />}<div className={`page-content ${page === "analytics" ? "analytics-content" : ""}`}>{content}</div></main>
  </div>;
}