import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 15000,
});

export const fetchOverview = () => api.get("/overview/").then((r) => r.data);
export const fetchProducts = (params) => api.get("/products/", { params }).then((r) => r.data);
export const fetchCampaigns = (params) => api.get("/campaigns/", { params }).then((r) => r.data);
export const fetchWinners = () => api.get("/campaigns/winners").then((r) => r.data);
export const fetchMetricsSummary = (days) => api.get("/metrics/summary", { params: { days } }).then((r) => r.data);
export const fetchDailyMetrics = (params) => api.get("/metrics/daily", { params }).then((r) => r.data);
export const fetchAgentLogs = (params) => api.get("/agents/logs", { params }).then((r) => r.data);
export const fetchAgentStatus = () => api.get("/agents/status").then((r) => r.data);
export const fetchInsights = () => api.get("/insights/").then((r) => r.data);
export const fetchCreatives = (params) => api.get("/creatives/", { params }).then((r) => r.data);

export const triggerAgent = (agentName) =>
  api.post("/agents/trigger", { agent_name: agentName }).then((r) => r.data);
export const pauseCampaign = (id) => api.patch(`/campaigns/${id}/pause`).then((r) => r.data);
export const activateCampaign = (id) => api.patch(`/campaigns/${id}/activate`).then((r) => r.data);
export const approveProduct = (id) => api.patch(`/products/${id}/approve`).then((r) => r.data);
export const rejectProduct = (id) => api.patch(`/products/${id}/reject`).then((r) => r.data);

export default api;
