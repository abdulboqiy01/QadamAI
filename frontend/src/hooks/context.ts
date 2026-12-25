import { createContext, useContext } from "react";
import type { Key } from "../i18n";
import type { Assistant, Draft, Lang, User } from "../types";

export type Route =
  | { name: "tools" | "home" | "assistants" | "plans" | "tasks" | "reminders" | "profile" | "settings" }
  | { name: "chat"; id: string; assistant: string }
  | { name: "plan"; id: string }
  | { name: "draft"; draft: Draft };

export type AppState = {
  user: User; setUser: (u: User) => void; lang: Lang; t: (k: Key) => string;
  assistants: Assistant[]; go: (r: Route) => void; back: () => void; replace: (r: Route) => void;
  formatDate: (iso: string) => string;
};

export const AppContext = createContext<AppState | null>(null);
export const useApp = () => useContext(AppContext)!;
