import { apiGet } from "./axios";

export const getMonitoring = () => apiGet("/api/monitoring");