import { useApp } from "../hooks/context";
import { lazy, Suspense, useState, useEffect } from "react";
import { ArrowRight, Lightbulb, Sparkles, Check, Star } from "lucide-react";
import { Buddy } from "./Art";
import {
  type Action,
  type Course,
  type Lesson,
  type Profile,
  type Result,
} from "./model";
const Editor = lazy(() => import("./Editor"));
export default function Player({
  c,
  l,
  p,
  action,
  busy,
  next,
  exit,
  mentor,
  onMentorOpened,
}: {
  mentor: boolean;
  onMentorOpened: () => void;
  c: Course;
  l: Lesson;
  p: Profile;
  action: Action;
  busy: boolean;
  next?: () => void;
  exit: () => void;
}) {
  const prev = p.progress[l.id];
  const { t } = useApp();
  const [idx, index] = useState(prev?.done ? 0 : prev?.step || 0);
  const step = l.steps[idx];
  const [value, set] = useState(prev?.draft ?? step.starter ?? "");
  const [hint, hinting] = useState(false),
    [result, answer] = useState<Result>(),
    [output, log] = useState(""),
    [finish, celebrate] = useState(false);
  const [history, remember] = useState("");
  const [question, ask] = useState(""),
    [reply, tell] = useState(""),
    [open, expand] = useState(mentor);
  useEffect(() => {
    if (mentor) {
      document
        .querySelector(".panel.tutor")
        ?.scrollIntoView({ block: "center" });
      onMentorOpened();
    }
  }, [mentor, onMentorOpened]);
  const [old] = useState({ rank: p.rank, badges: p.badges });
  const code = ["web", "python"].includes(step.type);
  const choose = ["multi", "order", "match"].includes(step.type);
  const fields = { lesson: l.id, step: idx, value };
  const selected = value ? value.split("|") : [];
  useEffect(() => {
    if (
      prev?.done ||
      busy ||
      result?.ok ||
      value === (prev?.draft ?? step.starter ?? "")
    )
      return;
    const timer = setTimeout(() => void action("draft", fields), 950);
    return () => clearTimeout(timer);
  }, [idx, value, busy, result, prev?.draft]);
  function update(v: string) {
    if (result?.ok) return;
    set(v.slice(0, 3500));
    answer(undefined);
    log("");
  }
  async function submit() {
    const r = await action("submit", fields);
    if (!r) return;
    answer(r);
    if (r.output !== undefined) log(r.output);
  }
  function advance() {
    if (idx === l.steps.length - 1) {
      celebrate(true);
    } else {
      index(idx + 1);
      set(l.steps[idx + 1].starter || "");
      answer(undefined);
      log("");
      hinting(false);
      tell("");
      remember("");
      ask("");
      expand(false);
    }
    scrollTo(0, 0);
  }
  if (finish)
    return (
      <div className="panel celebrate">
        <div className="confetti">
          {Array.from({ length: 18 }, (_, i) => (
            <i
              key={i}
              style={{
                left: ((i * 43) % 100) + "%",
                animationDelay: (i % 6) / 10 + "s",
              }}
            />
          ))}
        </div>
        <Buddy mood="win" />
        <h1>
          {l.project
            ? "Курс пройден!"
            : old.rank !== p.rank
              ? "Новый уровень · " + p.rank
              : "Урок пройден!"}
        </h1>
        <p>{l.name}</p>
        {result?.earned ? (
          <strong className="reward">+{result.earned} XP</strong>
        ) : (
          <small>Повторение без новых XP</small>
        )}
        {p.badges
          .filter((i) => !old.badges.includes(i))
          .map((i) => (
            <span className="rank" key={i}>
              <Star />
              {p.achievements[i]}
            </span>
          ))}
        {next && (
          <button className="cta" onClick={next}>
            Следующий урок <ArrowRight />
          </button>
        )}
        <button className="soft" onClick={exit}>
          К маршруту
        </button>
      </div>
    );
  return (
    <>
      <div className="meta">
        {c.title} · Блок {l.level} · Шаг {idx + 1} из {l.steps.length}
      </div>
      <div className="meter">
        <i
          style={{
            width: ((idx + Number(!!result?.ok)) / l.steps.length) * 100 + "%",
          }}
        />
      </div>
      <article className="panel">
        <h1>{l.name}</h1>
        <p>{l.body}</p>
        <pre>{l.example}</pre>
      </article>
      <article key={idx} className="panel exercise">
        <span className="eyebrow">
          {step.debug
            ? "ИСПРАВЬ ОШИБКУ"
            : l.project
              ? "ПРОЕКТ"
              : idx
                ? "ПРАКТИКА"
                : "ПРОВЕРЬ СЕБЯ"}
        </span>
        <h2>{step.q}</h2>
        {step.expected && (
          <details>
            <summary>Ожидаемый результат</summary>
            <pre>{step.expected}</pre>
          </details>
        )}
        {code ? (
          <Suspense fallback={<div className="skeleton" />}>
            <Editor
              code={value}
              change={update}
              starter={step.starter || ""}
              web={step.type === "web"}
              enabled={p.runner}
              loading={busy}
              run={async () => {
                const r = await action("run", fields);
                if (r)
                  log((r.ok ? "" : "Ошибка\n") + (r.output || "Нет вывода"));
              }}
            />
          </Suspense>
        ) : step.answers ? (
          <>
            {choose && (
              <div className="picked">
                {selected.join(" → ") || "Отметь варианты"}
              </div>
            )}
            {step.answers.map((a, i) => (
              <button
                key={a}
                className={"choice " + (selected.includes(a) ? "selected" : "")}
                onClick={() =>
                  update(
                    choose
                      ? (selected.includes(a)
                          ? selected.filter((x) => x !== a)
                          : [...selected, a]
                        ).join("|")
                      : a,
                  )
                }
              >
                <b>{i + 1}</b>
                {a}
                {selected.includes(a) && <Check />}
              </button>
            ))}
          </>
        ) : step.type === "writing" ? (
          <textarea
            rows={5}
            value={value}
            onChange={(e) => update(e.target.value)}
          />
        ) : (
          <input
            value={value}
            onChange={(e) => update(e.target.value)}
            placeholder="Твой ответ"
          />
        )}
        {output && (
          <pre aria-live="polite" className="console">
            {output}
          </pre>
        )}
        {result && (
          <div role="status" className={result.ok ? "correct" : "wrong"}>
            {result.ok
              ? "Верно! " + l.body
              : "Пока не получилось. " +
                (step.type === "python" ? "Сравни вывод с ожидаемым." : l.body)}
          </div>
        )}
        {result?.ok ? (
          <button className="cta" onClick={advance}>
            {idx === l.steps.length - 1 ? "Итоги" : "К практике"} <ArrowRight />
          </button>
        ) : (
          <button
            className="cta"
            disabled={
              !value.trim() || busy || (step.type === "python" && !p.runner)
            }
            onClick={submit}
          >
            {busy ? "Проверяю…" : "Проверить"}
          </button>
        )}
        <div className="flex">
          <button className="bare" onClick={() => hinting(!hint)}>
            <Lightbulb />
            Подсказка
          </button>
          <button className="bare" onClick={() => expand(!open)}>
            <Sparkles />
            {t("mentorTitle")}
          </button>
        </div>
        {hint && (
          <div className="notice">
            {step.debug
              ? "В конце строки for перед отступом нужен знак препинания."
              : step.type === "python"
                ? "Проверь отступы и границы. Если требуется функция, используй return."
                : step.type === "order"
                  ? "Начни с подлежащего или первого этапа."
                  : l.example}
          </div>
        )}
      </article>
      {open && (
        <article className="panel tutor">
          <div className="lineup">
            <Buddy mood="think" />
            <strong>{t("mentorTitle")} · Gemini</strong>
          </div>
          <p>{reply || t("mentorOffer")}</p>
          <textarea
            value={question}
            rows={2}
            maxLength={800}
            onChange={(e) => ask(e.target.value)}
            placeholder={t("mentorPlaceholder")}
          />
          <small>{t("mentorPrivacy")}</small>
          <button
            className="soft"
            disabled={busy}
            onClick={async () => {
              const r = await action("tutor", {
                ...fields,
                question:
                  history.slice(-2000) + "\n" + (question || t("mentorHint")),
                output: output.slice(0, 1500),
              });
              if (r?.reply) {
                tell(r.reply);
                remember(
                  (history + "\n" + question + "\n" + r.reply).slice(-2000),
                );
                ask("");
              }
            }}
          >
            {busy ? t("mentorBusy") : t("mentorAsk")}
          </button>
        </article>
      )}
    </>
  );
}
