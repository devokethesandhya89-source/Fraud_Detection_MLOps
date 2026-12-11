import { apiGet, apiPost } from "./axios";

export const getModel = () => apiGet("/api/model");
export const getModelMetrics = () => apiGet("/api/model/metrics");
export const retrainModel = (maxRows) =>
  apiPost(`/api/model/retrain?max_rows=${encodeURIComponent(maxRows)}`, {});
export const getRetrainingStatus = () => apiGet("/api/model/retrain/status");
export const rollbackModel = () => apiPost("/api/model/rollback", {});