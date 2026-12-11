import { apiGet } from "./axios";

export const getAnalytics = () => apiGet("/api/analytics");