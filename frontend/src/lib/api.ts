const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getHeaders() {
  const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

export async function request(path: string, options: RequestInit = {}) {
  const url = `${BASE_URL}${path}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      ...getHeaders(),
      ...(options.headers || {}),
    },
  });

  if (response.status === 401) {
    if (typeof window !== "undefined") {
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      localStorage.removeItem("email");
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "Something went wrong");
  }

  return response.json();
}

export const api = {
  auth: {
    login: async (credentials: any) => {
      const data = await request("/api/auth/login-json", {
        method: "POST",
        body: JSON.stringify(credentials),
      });
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("role", data.role);
      localStorage.setItem("email", data.email);
      return data;
    },
    register: (user: any) =>
      request("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(user),
      }),
    logout: () => {
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      localStorage.removeItem("email");
    },
    getUser: () => {
      return {
        email: localStorage.getItem("email"),
        role: localStorage.getItem("role"),
      };
    },
  },
  dashboard: {
    getStats: () => request("/api/dashboard/stats"),
  },
  assets: {
    list: () => request("/api/assets"),
    get: (id: string | number) => request(`/api/assets/${id}`),
    create: (asset: any) =>
      request("/api/assets", {
        method: "POST",
        body: JSON.stringify(asset),
      }),
    update: (id: string | number, updates: any) =>
      request(`/api/assets/${id}`, {
        method: "PUT",
        body: JSON.stringify(updates),
      }),
    delete: (id: string | number) =>
      request(`/api/assets/${id}`, {
        method: "DELETE",
      }),
    triggerScan: (id: string | number) =>
      request(`/api/assets/${id}/scan`, {
        method: "POST",
      }),
    getScans: (id: string | number) => request(`/api/assets/${id}/scans`),
    getSnapshots: (id: string | number) => request(`/api/assets/${id}/snapshots`),
  },
  logs: {
    list: () => request("/api/logs"),
    verify: () => request("/api/logs/verify"),
  },
};
export default api;
