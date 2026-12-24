import { useState } from "react";
import TaskRow from "../components/TaskRow";
import { ErrorBox, Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api } from "../services/api";
import { confirmAction } from "../services/telegram";

export default function PlanDetail({ id }: { id: string }) {
  const { t, go, back } = useApp();
  const plan = useLoad(() => api.plan(id));
  const [instruction, setInstruction] = useState("");
  const [newTask, setNewTask] = useState("");
  const { busy, error, run } = useAction();

  return (
    <Loaded data={plan.data} error={plan.error} retry={plan.reload}>
      {(p) => (
        <>
          <h1>{p.title}</h1>
          {p.summary && <p>{p.summary}</p>}
          {p.stages.map((stage) => (
            <section className="card" key={stage.id}>
              <h2>{stage.title}</h2>
              {stage.tasks.map((x) => <TaskRow key={x.id} task={x} onChange={plan.reload} />)}
            </section>
          ))}
          <section className="card">
            {p.other_tasks.map((x) => <TaskRow key={x.id} task={x} onChange={plan.reload} />)}
            <div className="row">
              <input value={newTask} maxLength={240} placeholder={t("taskTitle")}
                onChange={(e) => setNewTask(e.target.value)} />
              <button disabled={busy || !newTask.trim()} onClick={() => run(async () => {
                await api.createTask({ title: newTask.trim(), plan_id: id });
                setNewTask("");
                await plan.reload();
              })}>{t("add")}</button>
            </div>
          </section>
          <section className="card">
            <h2>{t("rebuild")}</h2>
            <textarea rows={2} maxLength={2000} value={instruction} placeholder={t("rebuildHint")}
              onChange={(e) => setInstruction(e.target.value)} />
            <button disabled={busy || instruction.trim().length < 3} onClick={() => run(async () => {
              go({ name: "draft", draft: await api.rebuildPlan(id, instruction.trim()) });
            })}>{busy ? t("loading") : t("rebuild")}</button>
          </section>
          <ErrorBox code={error} />
          <div className="row">
            <button className="ghost" onClick={() => run(async () => {
              await api.updatePlan(id, { status: p.status === "done" ? "active" : "done" });
              await plan.reload();
            })}>{p.status === "done" ? t("reopen") : t("markDone")}</button>
            <button className="danger" onClick={async () => {
              if (await confirmAction(t("sure"))) await run(async () => { await api.deletePlan(id); back(); });
            }}>{t("delete")}</button>
          </div>
        </>
      )}
    </Loaded>
  );
}
