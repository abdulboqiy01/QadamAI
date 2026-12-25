import type {
  Assistant, Conversation, Draft, Memory, Message, Plan, PlanItem, Reminder, Suggestion, Task, User,
} from "../types";
import { initData } from "./telegram";

const BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public code: string, public status: number) { super(code); }
}

async function raw(method: string, path: string, body?: unknown): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(BASE + path, {
      method,
      headers: {
        "X-Telegram-Init-Data": initData(),
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("network", 0);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(typeof data.detail === "string" ? data.detail : "internal_error", response.status);
  }
  return response;
}

export async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await raw(method, path, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const list = async <T>(path: string) => (await call<{ items: T[] }>("GET", path)).items;

/** Потоковый ответ (SSE поверх POST). */
export async function streamMessage(
  conversationId: string, content: string, onDelta: (text: string) => void,
): Promise<Message> {
  const response = await raw("POST", `/v1/conversations/${conversationId}/messages/stream`, { content });
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let end: number;
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      const block = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      // делим только по \n: U+2028/U+2029 внутри JSON не являются концом строки SSE
      const lines = block.split("\n");
      const event = lines.find((l) => l.startsWith("event: "))?.slice(7);
      const data = JSON.parse(lines.find((l) => l.startsWith("data: "))?.slice(6) ?? "{}");
      if (event === "delta") onDelta(data.text);
      else if (event === "done") return data.assistant_message as Message;
      else if (event === "error") throw new ApiError(data.code, 502);
    }
  }
  throw new ApiError("network", 0);
}

export const api = {
  me: () => call<User>("GET", "/v1/me"),
  updateMe: (patch: Partial<Pick<User, "language_mode" | "timezone" | "memory_consent">>) =>
    call<User>("PATCH", "/v1/me", patch),
  exportMe: () => call<unknown>("GET", "/v1/me/export"),
  deleteMe: () => call<void>("DELETE", "/v1/me"),
  assistants: () => list<Assistant>("/v1/assistants"),

  conversations: () => list<Conversation>("/v1/conversations"),
  createConversation: (assistant_key: string) =>
    call<Conversation>("POST", "/v1/conversations", { assistant_key }),
  deleteConversation: (id: string) => call<void>("DELETE", `/v1/conversations/${id}`),
  messages: (id: string) => list<Message>(`/v1/conversations/${id}/messages`),
  suggestMemories: (id: string) =>
    call<{ items: Suggestion[] }>("POST", `/v1/conversations/${id}/memory-suggestions`),

  memories: () => list<Memory>("/v1/memories"),
  addMemory: (m: Suggestion) => call<Memory>("POST", "/v1/memories", m),
  editMemory: (id: string, value: string) => call<Memory>("PATCH", `/v1/memories/${id}`, { value }),
  deleteMemory: (id: string) => call<void>("DELETE", `/v1/memories/${id}`),
  deleteAllMemories: () => call<void>("DELETE", "/v1/memories"),

  createDraft: (goal: string, assistant_key: string) =>
    call<Draft>("POST", "/v1/plans/drafts", { goal, assistant_key }),
  answerDraft: (id: string, answer: string) =>
    call<Draft>("POST", `/v1/plans/drafts/${id}/answers`, { answer }),
  confirmDraft: (id: string, create_reminders: boolean) =>
    call<{ plan_id: string }>("POST", `/v1/plans/drafts/${id}/confirm`, { create_reminders }),
  discardDraft: (id: string) => call<void>("DELETE", `/v1/plans/drafts/${id}`),
  plans: () => list<PlanItem>("/v1/plans"),
  plan: (id: string) => call<Plan>("GET", `/v1/plans/${id}`),
  updatePlan: (id: string, patch: { title?: string; status?: string }) =>
    call<void>("PATCH", `/v1/plans/${id}`, patch),
  deletePlan: (id: string) => call<void>("DELETE", `/v1/plans/${id}`),
  rebuildPlan: (id: string, instruction: string) =>
    call<Draft>("POST", `/v1/plans/${id}/rebuild`, { instruction }),

  tasks: () => list<Task>("/v1/tasks"),
  createTask: (body: { title: string; due_at?: string; plan_id?: string }) =>
    call<Task>("POST", "/v1/tasks", body),
  updateTask: (id: string, patch: { title?: string; status?: string; due_at?: string | null }) =>
    call<Task>("PATCH", `/v1/tasks/${id}`, patch),
  deleteTask: (id: string) => call<void>("DELETE", `/v1/tasks/${id}`),

  reminders: () => list<Reminder>("/v1/reminders"),
  createReminder: (body: { text: string; remind_at: string; recurrence: string }) =>
    call<Reminder>("POST", "/v1/reminders", body),
  updateReminder: (id: string, patch: { text?: string; remind_at?: string; recurrence?: string }) =>
    call<Reminder>("PATCH", `/v1/reminders/${id}`, patch),
  deleteReminder: (id: string) => call<void>("DELETE", `/v1/reminders/${id}`),
};
