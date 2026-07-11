const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  listInteractions: () => request("/api/interactions"),
  createInteraction: (payload) =>
    request("/api/interactions", { method: "POST", body: JSON.stringify(payload) }),
  updateInteraction: (id, payload) =>
    request(`/api/interactions/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  searchHcps: (q) => request(`/api/interactions/search/hcps?q=${encodeURIComponent(q)}`),
  searchMaterials: (q, kind) =>
    request(`/api/interactions/search/materials?q=${encodeURIComponent(q)}${kind ? `&kind=${kind}` : ""}`),
  sendChatMessage: (message) =>
    request("/api/chat", { method: "POST", body: JSON.stringify({ message }) }),
};
