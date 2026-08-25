const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("sih_token");
}

export function setToken(token: string) {
  localStorage.setItem("sih_token", token);
}

export function clearToken() {
  localStorage.removeItem("sih_token");
}

async function request(path: string, options: RequestInit = {}) {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res;
}

export const api = {
  login: async (email: string, password: string) => {
    const res = await request("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    return res.json();
  },
  me: async () => (await request("/api/v1/auth/me")).json(),

  listCases: async () => (await request("/api/v1/cases")).json(),
  createCase: async (payload: { title: string; description?: string; complaint_reference?: string; priority?: string }) =>
    (await request("/api/v1/cases", { method: "POST", body: JSON.stringify(payload) })).json(),
  getCase: async (id: string) => (await request(`/api/v1/cases/${id}`)).json(),
  listCaseWallets: async (id: string) => (await request(`/api/v1/cases/${id}/wallets`)).json(),
  listCaseRuns: async (id: string) => (await request(`/api/v1/cases/${id}/runs`)).json(),

  submitWallet: async (caseId: string, payload: { chain: string; address: string }) =>
    (await request(`/api/v1/cases/${caseId}/wallets`, { method: "POST", body: JSON.stringify(payload) })).json(),

  startAnalysis: async (caseId: string, walletId: string) =>
    (await request(`/api/v1/cases/${caseId}/analysis/start`, {
      method: "POST",
      body: JSON.stringify({ wallet_id: walletId }),
    })).json(),

  getAnalysis: async (caseId: string, runId: string) =>
    (await request(`/api/v1/cases/${caseId}/analysis/${runId}`)).json(),

  reportUrl: (caseId: string, runId: string) => {
    const token = getToken();
    return `${API_BASE}/api/v1/cases/${caseId}/analysis/${runId}/report`;
  },

  downloadReport: async (caseId: string, runId: string) => {
    const res = await request(`/api/v1/cases/${caseId}/analysis/${runId}/report`);
    return res.blob();
  },
};

export const CHAINS = ["ETH", "BTC", "BNB", "POLYGON", "TRON"];

export const CONFIDENCE_COLORS: Record<string, string> = {
  VERY_LOW: "#6b7280",
  LOW: "#eab308",
  MEDIUM: "#f97316",
  HIGH: "#ef4444",
  VERY_HIGH: "#dc2626",
};

export const SEVERITY_COLORS: Record<string, string> = {
  Low: "#22c55e",
  Moderate: "#eab308",
  High: "#f97316",
  Critical: "#ef4444",
};
