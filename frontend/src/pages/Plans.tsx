import { Loaded } from "../components/ui";
import { useApp } from "../hooks/context";
import { useLoad } from "../hooks/useLoad";
import { api } from "../services/api";

export default function Plans() {
  const { t, go } = useApp();
  const plans = useLoad(api.plans);
  return (
    <>
      <h1>{t("plans")}</h1>
      <button onClick={() => go({ name: "home" })}>+ {t("newPlan")}</button>
      <section className="card">
        <Loaded data={plans.data} error={plans.error} retry={plans.reload}>
          {(items) => items.map((p) => (
            <button className="item column" key={p.id} onClick={() => go({ name: "plan", id: p.id })}>
              <span>{p.status === "done" ? "✅ " : ""}{p.title}</span>
              <progress value={p.done} max={p.total || 1} />
              <small>{p.done}/{p.total}</small>
            </button>
          ))}
        </Loaded>
      </section>
    </>
  );
}
