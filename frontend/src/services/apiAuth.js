const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const ACCESS_KEY = "access_token";
const REFRESH_KEY = "refresh_token";

let refreshPromise = null;

export function setTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

async function refreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) {
    throw new Error("No refresh token available");
  }

  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE}/api/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    })
      .then(async (res) => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data?.access) {
          clearTokens();
          const msg = data?.detail || data?.message || "Session expired";
          const err = new Error(msg);
          err.status = res.status;
          err.data = data;
          throw err;
        }
        setTokens({ access: data.access, refresh: data.refresh || refresh });
        return data.access;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

async function request(path, { method = "GET", body, auth = false, headers = {}, retryOn401 = true } = {}) {
  const requestHeaders = { ...headers };

  if (auth) {
    const token = getAccessToken();
    if (token) requestHeaders.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: requestHeaders,
    body,
  });

  const data = await res.json().catch(() => ({}));
  if (auth && retryOn401 && res.status === 401 && getRefreshToken()) {
    await refreshAccessToken();
    return request(path, { method, body, auth, headers, retryOn401: false });
  }

  if (!res.ok) {
    const msg = data?.detail || data?.message || "Request failed";
    const err = new Error(msg);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export async function apiJson(path, { method = "GET", body, auth = false } = {}) {
  return request(path, {
    method,
    auth,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
}

export async function apiForm(path, { method = "POST", formData, body, auth = true } = {}) {
  return request(path, {
    method,
    auth,
    body: formData ?? body,
  });
}
