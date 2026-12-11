import { apiGet } from "./axios";

export const getTransactions = (options = {}) => {
  const query = new URLSearchParams(options).toString();
  return apiGet(`/api/transactions${query ? `?${query}` : ""}`);
};