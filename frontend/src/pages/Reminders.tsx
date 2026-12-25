import { useState } from "react";
import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";
import type { Reminder } from "../types";

export default function Reminders() {
  const { t, formatDate, user } = useApp();
  const reminders = useLoad(api.reminders);
  const [editing, setEditing] = useState<string>();
  const [text, setText] = useState("");
  const [when, setWhen] = useState("");
  const [recurrence, setRecurrence] = useState<Reminder["recurrence"]>("none");
  const { busy, error, run } = useAction();

  const reset = () => {
    setEditing(undefined);
    setText("");
    setWhen("");
    setRecurrence("none");
  };
  const submit = () =>
    run(async () => {
      if (editing) {
        await api.updateReminder(editing, {
          text: text.trim(),
          recurrence,
          ...(when ? { remind_at: when } : {}),
        });
      } else {
        await api.createReminder({
          text: text.trim(),
          remind_at: when,
          recurrence,
        });
      }
      reset();
      await reminders.reload();
    });

  return (
    <>
      <h1>{t("reminders")}</h1>
      <section className="card form">
        {!editing && (
          <button
            className="ghost"
            onClick={() => {
              setText(
                "QadamAI · " +
                  {
                    ru: "Пора пройти урок",
                    uz: "Dars vaqti",
                    en: "Time for a lesson",
                  }[user.language],
              );
              setRecurrence("daily");
            }}
          >
            📚{" "}
            {
              {
                ru: "Учиться каждый день",
                uz: "Har kuni o‘qish",
                en: "Daily learning",
              }[user.language]
            }
          </button>
        )}
        <input
          value={text}
          maxLength={500}
          placeholder={t("reminderText")}
          onChange={(e) => setText(e.target.value)}
        />
        <input
          type="datetime-local"
          value={when}
          aria-label={t("when")}
          onChange={(e) => setWhen(e.target.value)}
        />
        <select
          value={recurrence}
          aria-label={t("repeat")}
          onChange={(e) =>
            setRecurrence(e.target.value as Reminder["recurrence"])
          }
        >
          {(["none", "daily", "weekly", "monthly"] as const).map((r) => (
            <option key={r} value={r}>
              {t(r)}
            </option>
          ))}
        </select>
        <div className="row">
          <button
            disabled={busy || !text.trim() || (!editing && !when)}
            onClick={submit}
          >
            {editing ? t("save") : t("add")}
          </button>
          {editing && (
            <button className="ghost" onClick={reset}>
              {t("cancel")}
            </button>
          )}
        </div>
        <ErrorBox code={error} />
      </section>
      <section className="card">
        <Loaded
          data={reminders.data}
          error={reminders.error}
          retry={reminders.reload}
        >
          {(items) =>
            items.map((r) => (
              <div className="line" key={r.id}>
                <div className="grow">
                  <span>{r.text}</span>
                  <small>
                    {formatDate(r.remind_at)} · {t(r.recurrence)}
                    {r.status === "failed" ? ` · ⚠️ ${t("failed")}` : ""}
                  </small>
                </div>
                <button
                  className="ghost"
                  aria-label={t("edit")}
                  onClick={() => {
                    setEditing(r.id);
                    setText(r.text);
                    setRecurrence(r.recurrence);
                    setWhen("");
                  }}
                >
                  ✎
                </button>
                <button
                  className="ghost"
                  aria-label={t("delete")}
                  onClick={async () => {
                    if (await confirmAction(t("sure"))) {
                      await run(() => api.deleteReminder(r.id));
                      await reminders.reload();
                    }
                  }}
                >
                  ✕
                </button>
              </div>
            ))
          }
        </Loaded>
      </section>
    </>
  );
}
