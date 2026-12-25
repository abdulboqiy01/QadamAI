import { useCallback, useEffect, useState } from "react";
import { AppContext, type Route } from "./hooks/context";
import { useLoad } from "./hooks/useLoad";
import Academy, { CatalogPreview } from "./learning/Academy";
import { dict, errorText } from "./i18n";
import Assistants from "./pages/Assistants";
import Chat from "./pages/Chat";
import Draft from "./pages/Draft";
import Home from "./pages/Home";
import PlanDetail from "./pages/PlanDetail";
import Plans from "./pages/Plans";
import Profile from "./pages/Profile";
import Reminders from "./pages/Reminders";
import Settings from "./pages/Settings";
import Tasks from "./pages/Tasks";
import { api } from "./services/api";
import { initData, webApp } from "./services/telegram";
import type { Lang, User } from "./types";

const TABS = [
  ["home", "🏠"],
  ["assistants", "💬"],
  ["plans", "📋"],
  ["tasks", "✅"],
  ["reminders", "⏰"],
  ["profile", "👤"],
] as const;

function guessLang(): Lang {
  const code = webApp()?.initDataUnsafe?.user?.language_code?.slice(0, 2);
  return code === "uz" || code === "en" ? code : "ru";
}

export default function App() {
  const insideTelegram = Boolean(initData());
  useEffect(() => {
    webApp()?.ready();
    webApp()?.expand();
  }, []);
  if (!insideTelegram) {
    return (
      <CatalogPreview
        lang={guessLang()}
        message={dict[guessLang()].openInTelegram}
      />
    );
  }
  return <Authorized />;
}

function Authorized() {
  const boot = useLoad(async () => Promise.all([api.me(), api.assistants()]));
  const [updated, setUser] = useState<User>();
  const [stack, setStack] = useState<Route[]>(() =>
    new URLSearchParams(location.search).get("qadam") === "settings"
      ? [{ name: "home" }, { name: "settings" }]
      : [{ name: "home" }],
  );
  const route = stack[stack.length - 1];

  const back = useCallback(
    () => setStack((s) => (s.length > 1 ? s.slice(0, -1) : s)),
    [],
  );
  const go = useCallback((r: Route) => setStack((s) => [...s, r]), []);
  const replace = useCallback(
    (r: Route) => setStack((s) => [...s.slice(0, -1), r]),
    [],
  );

  useEffect(() => {
    const button = webApp()?.BackButton;
    if (!button) return;
    if (stack.length > 1) button.show();
    else button.hide();
    button.onClick(back);
    return () => button.offClick(back);
  }, [stack.length, back]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [route]);

  const user = updated ?? boot.data?.[0];
  useEffect(() => {
    if (user) document.documentElement.lang = user.language;
  }, [user]);

  if (boot.error) {
    const lang = guessLang();
    return (
      <main className="shell">
        <div className="error">
          {errorText(boot.error, lang)}
          <button className="link" onClick={boot.reload}>
            {dict[lang].retry}
          </button>
        </div>
      </main>
    );
  }
  if (!user || !boot.data)
    return (
      <main className="shell">
        <p className="muted center">{dict[guessLang()].loading}</p>
      </main>
    );

  const lang: Lang = user.language;
  const state = {
    user,
    setUser,
    lang,
    assistants: boot.data[1],
    go,
    back,
    replace,
    t: (k: keyof (typeof dict)["ru"]) => dict[lang][k],
    formatDate: (iso: string) =>
      new Intl.DateTimeFormat(lang === "uz" ? "uz-Latn-UZ" : lang, {
        dateStyle: "medium",
        timeStyle: "short",
        timeZone: user.timezone,
      }).format(new Date(iso)),
  };

  const page = () => {
    switch (route.name) {
      case "tools":
        return <Home />;
      case "home":
        return null;
      case "assistants":
        return <Assistants />;
      case "chat":
        return (
          <Chat key={route.id} id={route.id} assistantKey={route.assistant} />
        );
      case "plans":
        return <Plans />;
      case "plan":
        return <PlanDetail key={route.id} id={route.id} />;
      case "draft":
        return (
          <Draft
            key={route.draft.id + route.draft.status}
            draft={route.draft}
          />
        );
      case "tasks":
        return <Tasks />;
      case "reminders":
        return <Reminders />;
      case "profile":
        return <Profile />;
      case "settings":
        return <Settings />;
    }
  };

  return (
    <AppContext.Provider value={state}>
      {route.name === "home" ? (
        <Academy />
      ) : (
        <>
          <main className="shell">
            {stack.length > 1 && (
              <button className="link" onClick={back}>
                ← {state.t("back")}
              </button>
            )}
            {page()}
          </main>
          <nav className="tabs">
            {TABS.map(([name, icon]) => (
              <button
                key={name}
                className={route.name === name ? "active" : ""}
                onClick={() => setStack([{ name }])}
              >
                <span>{icon}</span>
                {state.t(name)}
              </button>
            ))}
          </nav>
        </>
      )}
    </AppContext.Provider>
  );
}
