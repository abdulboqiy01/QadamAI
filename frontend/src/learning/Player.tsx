import { useApp } from "../hooks/context";
import { lazy, Suspense, useState, useEffect } from "react";
import { ArrowRight, Lightbulb, Sparkles, Check, Star } from "lucide-react";
import Exercise, { Listening } from "./Exercise";
import { complete } from "./model";
import { X, ChevronLeft, Clock3, Flame, Target } from "lucide-react";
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
  const [intro, page] = useState(
    mentor || (!prev?.done && (prev?.step || prev?.draft || prev?.errors))
      ? 2
      : 0,
  );
  const [responses, save] = useState<Record<number, string>>(
    prev?.done ? {} : { ...prev?.responses },
  );
  const [started] = useState(Date.now);
  const [elapsed, time] = useState(0);
  const [attempts, track] = useState(
    prev?.done ? 0 : (prev?.errors || 0) + (prev?.step || 0),
  );
  const phase = intro < 2 ? intro : idx + 2;
  const total = l.steps.length + 2;
  const listening = l.id === "english-5" && idx === 1;
  const heading =
    step.type === "match"
      ? t("studyMatch")
      : step.debug
        ? t("studyDebug")
        : l.project
          ? t("studyProject")
          : listening
            ? t("studyListen")
            : step.type === "writing"
              ? t("studyWrite")
              : l.id === "english-4"
                ? t("studyRead")
                : c.id === "security"
                  ? t("studyCase")
                  : idx
                    ? t("studyTry")
                    : t("studyCheck");

  const fields = { lesson: l.id, step: idx, value };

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
    if (result?.ok || busy) return;
    set(v.slice(0, 3500));
    answer(undefined);
    log("");
  }
  async function submit() {
    const r = await action("submit", fields);
    if (!r) return;
    if (r.ok) save((old) => ({ ...old, [idx]: value }));
    track((n) => n + 1);
    time(Math.round((Date.now() - started) / 1000));
    answer(r);
    if (r.output !== undefined)
      log(
        step.type === "writing"
          ? t("studyWritingNote")
          : step.type === "web"
            ? t("studyKeys")
            : r.output.replace("Тесты:", "Tests:"),
      );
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
        <span className="seal">
          <Check size={38} />
        </span>
        <h1>
          {complete(c, p) === c.lessons.length
            ? t("studyCourseDone")
            : t("studySummary")}
        </h1>
        <div className="metrics">
          <div>
            <Target />
            {t("studyAccuracy")}
            <strong>
              {Math.round(
                (100 * l.steps.length) / Math.max(l.steps.length, attempts),
              )}
              %
            </strong>
          </div>
          <div>
            <Clock3 />
            {t("studyMinutes")}
            <strong>
              {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, "0")}
            </strong>
          </div>
          <div>
            <Flame />
            {t("studySeries")}
            <strong>{p.streak}</strong>
          </div>
        </div>
        <b>
          {c.title} · {complete(c, p)}/{c.lessons.length}
        </b>
        <div className="meter">
          <i
            style={{ width: (100 * complete(c, p)) / c.lessons.length + "%" }}
          />
        </div>
        <p>
          {l.name} · {t("studySaved")}
        </p>
        {result?.earned ? (
          <strong className="reward">+{result.earned} XP</strong>
        ) : (
          <small>{t("studyNoXP")}</small>
        )}
        {p.badges
          .filter((i) => !old.badges.includes(i))
          .map((i) => (
            <span className="rank" key={i}>
              <Star />
              {p.achievements[i]}
            </span>
          ))}
        <details className="recap">
          <summary>{t("studyReview")}</summary>
          {l.steps.map((s, i) => (
            <div key={i}>
              <strong>{s.q}</strong>
              <pre>{responses[i]}</pre>
            </div>
          ))}
        </details>
        {next && (
          <button className="cta" onClick={next}>
            {t("studyNext")} <ArrowRight />
          </button>
        )}
        <button className="soft" onClick={exit}>
          {t("studyRoad")}
        </button>
      </div>
    );
  return (
    <>
      <div className="lessonHead">
        <button
          className="bare"
          aria-label={t("navBack")}
          onClick={() => (intro === 0 ? exit() : page(intro - 1))}
        >
          <ChevronLeft />
        </button>
        <div>
          <small>
            {c.title} · {t("studyStep")} {phase + 1}/{total}
          </small>
          <h2>{l.name}</h2>
        </div>
        <button className="bare" aria-label={t("studyExit")} onClick={exit}>
          <X />
        </button>
      </div>
      <div className="meter">
        <i
          style={{
            width:
              ((phase + Number(intro === 2 && !!result?.ok)) / total) * 100 +
              "%",
          }}
        />
      </div>
      {intro < 2 ? (
        <article key={intro} className="panel studyPage">
          <span className="eyebrow">
            {intro === 0 ? t("studyLearn") : t("studyExample")}
          </span>
          {intro === 0 ? (
            <>
              <h1>{l.name}</h1>
              <p>{l.body}</p>
            </>
          ) : (
            <>
              <h2>{l.name}</h2>
              <pre>{l.example}</pre>
            </>
          )}
          <button
            className="cta"
            onClick={() => {
              page(intro + 1);
              window.scrollTo(0, 0);
            }}
          >
            {t("courseContinue")}
            <ArrowRight />
          </button>
        </article>
      ) : (
        <>
          <article key={idx} className="panel exercise">
            <span className="eyebrow">{heading}</span>
            {listening ? (
              <>
                <Listening phrase="Ten past six" />
                <h2>H:MM</h2>
              </>
            ) : (
              <h2>{step.q}</h2>
            )}
            {(l.id === "english-4" || (c.id === "security" && idx === 0)) && (
              <blockquote>{l.example}</blockquote>
            )}
            {step.expected &&
              step.type === "python" &&
              (result || !step.expected.includes("→")) && (
                <pre>{step.expected}</pre>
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
                    if (r) log((r.ok ? "" : "×\n") + (r.output || "—"));
                  }}
                />
              </Suspense>
            ) : (
              <Exercise step={step} value={value} update={update} />
            )}
            {output && (
              <pre aria-live="polite" className="console">
                {output}
              </pre>
            )}
            {result && (
              <div role="status" className={result.ok ? "correct" : "wrong"}>
                <b>{result.ok ? t("studyCorrect") : t("studyWrong")}</b>
                {result.ok && <pre>{value}</pre>}
                <p>{l.body}</p>
              </div>
            )}
            {result?.ok ? (
              <button className="cta" onClick={advance}>
                {idx === l.steps.length - 1
                  ? t("studyResult")
                  : t("courseContinue")}{" "}
                <ArrowRight />
              </button>
            ) : (
              <button
                className="cta"
                disabled={
                  !value.trim() || busy || (step.type === "python" && !p.runner)
                }
                onClick={submit}
              >
                {busy ? "…" : t("studyVerify")}
              </button>
            )}
            <div className="flex">
              <button className="bare" onClick={() => hinting(!hint)}>
                <Lightbulb />
                {t("studyHint")}
              </button>
              <button className="bare" onClick={() => expand(!open)}>
                <Sparkles />
                {t("mentorTitle")}
              </button>
            </div>
            {hint && (
              <div className="notice">{result ? l.example : l.body}</div>
            )}
          </article>
          {open && !result?.ok && (
            <article className="panel tutor">
              <div className="lineup">
                <Sparkles />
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
                      history.slice(-2000) +
                      "\n" +
                      (question || t("mentorHint")),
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
      )}{" "}
    </>
  );
}
