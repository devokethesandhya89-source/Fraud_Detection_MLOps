import { apiPost } from "./axios";

export const predictTransaction = (transaction) =>
  apiPost("/api/predictions", transaction);