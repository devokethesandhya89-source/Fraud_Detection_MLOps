export default function ErrorMessage({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="error-message" role="alert">
      <span>{message}</span>
      {onRetry && <button className="button button-muted" onClick={onRetry}>Retry</button>}
    </div>
  );
}