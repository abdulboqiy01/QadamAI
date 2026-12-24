import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";

export default function Assistants() {
  const { t, lang, assistants, go, formatDate } = useApp();
  const { busy, error, run } = useAction();
  const history = useLoad(api.conversations);
  const icon = (key: string) => assistants.find((a) => a.key === key)?.icon ?? "🤖";

  return (
    <>
      <h1>{t("assistants")}</h1>
      <ErrorBox code={error} />
      <div className="grid">
        {assistants.map((a) => (
          <button className="tile" key={a.key} disabled={busy} onClick={() => run(async () => {
            const c = await api.createConversation(a.key);
            go({ name: "chat", id: c.id, assistant: a.key });
          })}>
            <span className="icon">{a.icon}</span>
            <strong>{a.title[lang]}</strong>
            <small>{a.description[lang]}</small>
          </button>
        ))}
      </div>
      <section className="card">
        <h2>{t("chats")}</h2>
        <Loaded data={history.data} error={history.error} retry={history.reload}>
          {(items) => items.map((c) => (
            <div className="line" key={c.id}>
              <button className="item" onClick={() => go({ name: "chat", id: c.id, assistant: c.assistant_key })}>
                <span>{icon(c.assistant_key)} {c.title ?? "…"}</span>
                <small>{formatDate(c.updated_at)}</small>
              </button>
              <button className="ghost" aria-label={t("delete")} onClick={async () => {
                if (await confirmAction(t("sure"))) {
                  await run(() => api.deleteConversation(c.id));
                  await history.reload();
                }
              }}>✕</button>
            </div>
          ))}
        </Loaded>
      </section>
    </>
  );
}
