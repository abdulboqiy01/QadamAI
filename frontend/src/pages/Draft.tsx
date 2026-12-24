import { useState } from "react";
import { ErrorBox } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction } from "../hooks/useLoad";
import { api } from "../services/api";
import type { Draft as DraftType } from "../types";

export default function Draft({ draft }: { draft: DraftType }) {
  const { t, replace, back } = useApp();
  const [answer, setAnswer] = useState("");
  const [remind, setRemind] = useState(true);
  const { busy, error, run } = useAction();
  const p = draft.payload;
  const discard = () => run(async () => { await api.discardDraft(draft.id); back(); });

  if (draft.status === "needs_info") {
    return (
      <section className="card">
        <ol>{p.questions.map((q) => <li key={q}>{q}</li>)}</ol>
        <textarea rows={5} maxLength={3000} value={answer} placeholder={t("answer")}
          onChange={(e) => setAnswer(e.target.value)} />
        <ErrorBox code={error} />
        <div className="row">
          <button disabled={busy || !answer.trim()} onClick={() => run(async () => {
            replace({ name: "draft", draft: await api.answerDraft(draft.id, answer.trim()) });
            setAnswer("");
          })}>{busy ? t("loading") : t("next")}</button>
          <button className="ghost" disabled={busy} onClick={discard}>{t("cancel")}</button>
        </div>
      </section>
    );
  }

  return (
    <>
      <p className="notice">{t("draftNote")}{draft.plan_id ? ` ${t("replaceNote")}` : ""}</p>
      <h1>{p.title}</h1>
      <p>{p.summary}</p>
      {p.stages.map((stage, i) => (
        <section className="card" key={i}>
          <h2>{i + 1}. {stage.title}</h2>
          {stage.description && <p className="muted">{stage.description}</p>}
          <ul>{stage.tasks.map((task, j) => (
            <li key={j}>{task.title}{task.due_date && <small> — {task.due_date}</small>}</li>
          ))}</ul>
        </section>
      ))}
      {(["assumptions", "verify"] as const).map((key) => p[key].length > 0 && (
        <section className="card" key={key}>
          <h2>{t(key)}</h2>
          <ul>{p[key].map((x) => <li key={x}>{x}</li>)}</ul>
        </section>
      ))}
      <label className="check">
        <input type="checkbox" checked={remind} onChange={(e) => setRemind(e.target.checked)} />
        {t("withReminders")}
      </label>
      <ErrorBox code={error} />
      <div className="row">
        <button disabled={busy} onClick={() => run(async () => {
          const { plan_id } = await api.confirmDraft(draft.id, remind);
          replace({ name: "plan", id: plan_id });
        })}>{t("save")}</button>
        <button className="ghost" disabled={busy} onClick={discard}>{t("cancel")}</button>
      </div>
    </>
  );
}
