import { useState } from "react";
import { useApp } from "../hooks/context";
import { useAction } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";
import type { Task } from "../types";
import { ErrorBox } from "./ui";

export default function TaskRow({ task, onChange }: { task: Task; onChange: () => unknown }) {
  const { t, formatDate } = useApp();
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title);
  const [due, setDue] = useState("");
  const { busy, error, run } = useAction();
  const apply = (action: () => Promise<unknown>) => run(async () => { await action(); await onChange(); });

  return (
    <div>
      <div className="line">
        <input type="checkbox" checked={task.status === "done"} disabled={busy} aria-label={task.title}
          onChange={() => apply(() => api.updateTask(task.id, { status: task.status === "done" ? "todo" : "done" }))} />
        <div className={`grow ${task.status === "done" ? "done" : ""}`}>
          <span>{task.title}</span>
          {task.due_at && <small>{t("due")}: {formatDate(task.due_at)}</small>}
        </div>
        <button className="ghost" aria-label={t("edit")} onClick={() => setEditing(!editing)}>✎</button>
      </div>
      {editing && (
        <div className="form">
          <input value={title} maxLength={240} onChange={(e) => setTitle(e.target.value)} />
          <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} aria-label={t("due")} />
          <div className="row">
            <button disabled={busy || !title.trim()} onClick={() => apply(async () => {
              await api.updateTask(task.id, { title: title.trim(), ...(due ? { due_at: due } : {}) });
              setEditing(false);
            })}>{t("save")}</button>
            <button className="danger" disabled={busy} onClick={async () => {
              if (await confirmAction(t("sure"))) await apply(() => api.deleteTask(task.id));
            }}>{t("delete")}</button>
          </div>
        </div>
      )}
      <ErrorBox code={error} />
    </div>
  );
}
