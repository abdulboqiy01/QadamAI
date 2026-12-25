import { useState } from "react";
import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";
import type { Memory, User } from "../types";

const CATEGORIES = ["fact", "goal", "preference", "context"] as const;

export default function Settings() {
  const { t, user, setUser } = useApp();
  const memories = useLoad(api.memories);
  const [zone, setZone] = useState(user.timezone);
  const [value, setValue] = useState("");
  const [category, setCategory] = useState<Memory["category"]>("fact");
  const [editing, setEditing] = useState<{ id: string; value: string }>();
  const { busy, error, run } = useAction();

  const update = (patch: Parameters<typeof api.updateMe>[0]) => run(async () => {
    const next: User = await api.updateMe(patch);
    setUser(next);
    setZone(next.timezone);
  });
  const change = (action: () => Promise<unknown>) => run(async () => { await action(); await memories.reload(); });

  return (
    <>
      <h1>{t("settings")}</h1>
      <ErrorBox code={error} />
      <section className="card form">
        <label>{t("language")}
          <select value={user.language_mode} disabled={busy}
            onChange={(e) => update({ language_mode: e.target.value as User["language_mode"] })}>
            <option value="auto">{t("auto")}</option>
            <option value="uz">🇺🇿 O‘zbekcha</option>
            <option value="ru">🇷🇺 Русский</option>
            <option value="en">🇬🇧 English</option>
          </select>
        </label>
        <label>{t("timezone")}
          <input value={zone} maxLength={64} onChange={(e) => setZone(e.target.value)} />
        </label>
        <div className="row">
          <button disabled={busy || zone === user.timezone} onClick={() => update({ timezone: zone.trim() })}>
            {t("save")}
          </button>
          <button className="ghost" disabled={busy}
            onClick={() => update({ timezone: Intl.DateTimeFormat().resolvedOptions().timeZone })}>
            {t("useDevice")}
          </button>
        </div>
      </section>
      <section className="card form">
        <h2>{t("memory")}</h2>
        <label className="check">
          <input type="checkbox" checked={user.memory_consent} disabled={busy}
            onChange={(e) => update({ memory_consent: e.target.checked })} />
          {t("consent")}
        </label>
        <p className="muted">{t("consentNote")}</p>
        {user.memory_consent && <>
          <input value={value} maxLength={500} placeholder={t("memoryValue")} onChange={(e) => setValue(e.target.value)} />
          <div className="row">
            <select value={category} onChange={(e) => setCategory(e.target.value as Memory["category"])}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{t(c)}</option>)}
            </select>
            <button disabled={busy || !value.trim()} onClick={() => change(async () => {
              await api.addMemory({ key: value.trim().slice(0, 100), value: value.trim(), category });
              setValue("");
            })}>{t("add")}</button>
          </div>
        </>}
        <Loaded data={memories.data} error={memories.error} retry={memories.reload}>
          {(items) => <>
            {items.map((m) => editing?.id === m.id ? (
              <div className="row" key={m.id}>
                <input value={editing.value} maxLength={500}
                  onChange={(e) => setEditing({ id: m.id, value: e.target.value })} />
                <button onClick={() => change(async () => {
                  await api.editMemory(m.id, editing.value);
                  setEditing(undefined);
                })}>{t("save")}</button>
              </div>
            ) : (
              <div className="line" key={m.id}>
                <div className="grow"><span>{m.memory_value}</span><small>{t(m.category)}</small></div>
                <button className="ghost" aria-label={t("edit")}
                  onClick={() => setEditing({ id: m.id, value: m.memory_value })}>✎</button>
                <button className="ghost" aria-label={t("delete")}
                  onClick={() => change(() => api.deleteMemory(m.id))}>✕</button>
              </div>
            ))}
            <button className="danger" onClick={async () => {
              if (await confirmAction(t("sure"))) await change(api.deleteAllMemories);
            }}>{t("deleteAll")}</button>
          </>}
        </Loaded>
      </section>
    </>
  );
}
