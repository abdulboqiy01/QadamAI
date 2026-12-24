const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
export function initData() {
  return window.Telegram?.WebApp?.initData || "";
}
async function request(path: string, options: RequestInit = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-Telegram-Init-Data": initData(),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  return response.json();
}
export const api = {
  assistants: () => request("/v1/assistants"),
  conversations: () => request("/v1/conversations"),
  createConversation: (assistant_key: string) =>
    request("/v1/conversations", { method: "POST", body: JSON.stringify({ assistant_key }) }),
  messages: (id: string) => request(`/v1/conversations/${id}/messages`),
  send: (id: string, content: string, language: string) =>
    request(`/v1/conversations/${id}/messages`, {
      method: "POST", body: JSON.stringify({ content, language }),
    }),
  tasks: () => request("/v1/tasks"),
  createTask: (title: string) => request("/v1/tasks", {
    method: "POST", body: JSON.stringify({ title }),
  }),
};
