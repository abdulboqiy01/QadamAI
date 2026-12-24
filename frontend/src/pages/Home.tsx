import { useState } from "react";
import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";

export default function Home() {
  const { t, lang, user, go, assistants, formatDate } = useApp();
  const [goal, setGoal] = useState("");
  const [assistant, setAssistant] = useState("general");
  const { busy, error, run } = useAction();
  const tasks = useLoad(async () => (await api.tasks()).filter((x) => x.status === "todo").slice(0, 5));

  const build = () => run(async () => {
    go({ name: "draft", draft: await api.createDraft(goal.trim(), assistant) });
  });

  return (
    <>
      <section className="hero">
        <h1>{t("hello")}{user.display_name ? `, ${user.display_name.split(" ")[0]}` : ""}</h1>
        <p className="muted">{t("tagline")}</p>
      </section>
      <section className="card">
        <h2>{t("newPlan")}</h2>
        <textarea value={goal} maxLength={2000} rows={3} placeholder={t("goalHint")}
          onChange={(e) => setGoal(e.target.value)} />
        <div className="row">
          <select value={assistant} onChange={(e) => setAssistant(e.target.value)} aria-label={t("assistant")}>
            {assistants.map((a) => <option key={a.key} value={a.key}>{a.icon} {a.title[lang]}</option>)}
          </select>
          <button onClick={build} disabled={busy || goal.trim().length < 3}>
            {busy ? t("loading") : t("buildPlan")}
          </button>
        </div>
        <ErrorBox code={error} />
      </section>
      <section className="card">
        <h2>{t("openTasks")}</h2>
        <Loaded data={tasks.data} error={tasks.error} retry={tasks.reload}>
          {(items) => items.map((x) => (
            <button className="item" key={x.id} onClick={() => go({ name: "tasks" })}>
              <span>{x.title}</span>{x.due_at && <small>{formatDate(x.due_at)}</small>}
            </button>
          ))}
        </Loaded>
      </section>
    </>
  );
}
