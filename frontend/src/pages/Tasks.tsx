import { useState } from "react";
import TaskRow from "../components/TaskRow";
import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";

export default function Tasks() {
  const { t } = useApp();
  const tasks = useLoad(api.tasks);
  const [title, setTitle] = useState("");
  const [due, setDue] = useState("");
  const { busy, error, run } = useAction();

  return (
    <>
      <h1>{t("tasks")}</h1>
      <section className="card form">
        <input value={title} maxLength={240} placeholder={t("taskTitle")} onChange={(e) => setTitle(e.target.value)} />
        <input type="datetime-local" value={due} aria-label={t("due")} onChange={(e) => setDue(e.target.value)} />
        <button disabled={busy || !title.trim()} onClick={() => run(async () => {
          await api.createTask({ title: title.trim(), ...(due ? { due_at: due } : {}) });
          setTitle("");
          setDue("");
          await tasks.reload();
        })}>{t("add")}</button>
        <ErrorBox code={error} />
      </section>
      <section className="card">
        <Loaded data={tasks.data} error={tasks.error} retry={tasks.reload}>
          {(items) => items.map((x) => <TaskRow key={x.id} task={x} onChange={tasks.reload} />)}
        </Loaded>
      </section>
    </>
  );
}
