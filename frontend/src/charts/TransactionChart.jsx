export default function TransactionChart({ items }) {
  const buckets = Array.from({ length: 5 }, () => 0);
  const amounts = items.map((item) => Number(item.request_data.amount)).filter(Number.isFinite);
  const maximum = Math.max(0, ...amounts);
  for (const amount of amounts) {
    const index = maximum === 0 ? 0 : Math.min(4, Math.floor((amount / (maximum + 1)) * 5));
    buckets[index] += 1;
  }
  const top = Math.max(1, ...buckets);
  return <div className="chart" role="img" aria-label="Transaction amounts across recent predictions">
    {buckets.map((count, index) => <div className="chart-column" key={index}>
      <div className="chart-bars"><i style={{ height: `${(count / top) * 100}%` }} /></div>
      <span>{maximum > 0 ? `${((maximum * index) / 5).toLocaleString()}–${((maximum * (index + 1)) / 5).toLocaleString()}` : "0"}</span><small>{count} records</small>
    </div>)}
  </div>;
}