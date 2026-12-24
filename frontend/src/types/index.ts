export type Lang = "uz" | "ru" | "en";
export type Localized = Record<Lang, string>;
export type User = {
  id: string; telegram_id: number; language: Lang; language_mode: Lang | "auto";
  timezone: string; display_name: string | null; memory_consent: boolean;
};
export type Assistant = {
  key: string; icon: string; title: Localized; description: Localized; disclaimer: Localized | null;
};
export type Conversation = { id: string; assistant_key: string; title: string | null; updated_at: string };
export type Message = { id: string; role: "user" | "assistant"; content: string };
export type Task = {
  id: string; title: string; description: string | null; status: "todo" | "done"; due_at: string | null;
};
export type PlanItem = {
  id: string; title: string; status: "active" | "done" | "archived"; total: number; done: number;
};
export type Plan = {
  id: string; title: string; summary: string | null; status: PlanItem["status"]; version: number;
  stages: { id: string; title: string; description: string | null; tasks: Task[] }[];
  other_tasks: Task[];
};
export type Draft = {
  id: string; plan_id: string | null; status: "needs_info" | "ready" | "confirmed";
  payload: {
    questions: string[]; title: string; summary: string; assumptions: string[]; verify: string[];
    stages: { title: string; description: string | null;
      tasks: { title: string; description: string | null; due_date: string | null }[] }[];
  };
};
export type Reminder = {
  id: string; text: string; recurrence: "none" | "daily" | "weekly" | "monthly";
  remind_at: string; status: "scheduled" | "failed";
};
export type Memory = {
  id: string; memory_key: string; memory_value: string; category: "preference" | "goal" | "fact" | "context";
};
export type Suggestion = { key: string; value: string; category: Memory["category"] };
