import { useState } from "react";
import { ErrorBox } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";

export default function Profile() {
  const { t, user, go } = useApp();
  const [dump, setDump] = useState("");
  const [deleted, setDeleted] = useState(false);
  const { busy, error, run } = useAction();

  if (deleted) return <p className="card">{t("deleted")}</p>;
  return (
    <>
      <h1>{t("profile")}</h1>
      <section className="card">
        <strong>{user.display_name ?? "—"}</strong>
        <small>Telegram ID: {user.telegram_id}</small>
        <small>{user.timezone}</small>
      </section>
      <button onClick={() => go({ name: "settings" })}>{t("settings")}</button>
      <button className="ghost" disabled={busy} onClick={() => run(async () =>
        setDump(JSON.stringify(await api.exportMe(), null, 2)))}>{t("export")}</button>
      {dump && <section className="card">
        <textarea readOnly rows={10} value={dump} />
        <button onClick={() => run(() => navigator.clipboard.writeText(dump))}>{t("copy")}</button>
      </section>}
      <button className="danger" disabled={busy} onClick={async () => {
        if (await confirmAction(t("sure"))) await run(async () => { await api.deleteMe(); setDeleted(true); });
      }}>{t("deleteAccount")}</button>
      <ErrorBox code={error} />
    </>
  );
}
