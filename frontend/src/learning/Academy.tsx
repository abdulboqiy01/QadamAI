import { dict } from "../i18n";
import type { Lang } from "../types";
import { useEffect, useState, useRef } from "react";
import {
  House,
  BookOpen,
  Map,
  Trophy,
  UserRound,
  Flame,
  Zap,
  ArrowRight,
  ChevronRight,
  ChevronLeft,
  Check,
  Star,
  Goal,
  Settings,
  Clock3,
  Target,
  GraduationCap,
  Sparkles,
  CalendarDays,
  MessagesSquare,
  Bell,
  BookMarked,
} from "lucide-react";
import { useLoad, codeOf } from "../hooks/useLoad";
import { useApp } from "../hooks/context";
import { webApp } from "../services/telegram";
import Roadmap from "./Roadmap";
import { Summit, Stamp } from "./Art";
import {
  courses,
  profile,
  send,
  complete,
  nextLesson,
  type Action,
  type Course,
  type Profile,
  type Lesson,
} from "./model";
import Player from "./Player";

const tabs = [House, Map, BookOpen, Sparkles, UserRound];
function Bar({ value }: { value: number }) {
  return (
    <div
      className="meter"
      role="progressbar"
      aria-valuenow={Math.round(value)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <i style={{ width: Math.min(value, 100) + "%" }} />
    </div>
  );
}
function Count({ n }: { n: number }) {
  const [value, set] = useState(n);
  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      set(n);
      return;
    }
    const start = performance.now();
    let frame = 0;
    function draw(time: number) {
      const t = Math.min(1, (time - start) / 500);
      set(Math.round(value + (n - value) * t));
      if (t < 1) frame = requestAnimationFrame(draw);
    }
    frame = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(frame);
  }, [n]);
  return <>{value}</>;
}
function Logo() {
  return (
    <strong className="logo">
      <span>
        <GraduationCap size={24} />
      </span>
      Qadam<b>AI</b>
    </strong>
  );
}
function Card({
  c,
  p,
  open,
  lang = "ru",
}: {
  lang?: Lang;
  c: Course;
  p?: Profile;
  open: () => void;
}) {
  const words = dict[lang];
  const pct = Math.round((complete(c, p) * 100) / c.lessons.length);
  return (
    <button className={"course " + c.id} onClick={open}>
      <div className="flex">
        <Stamp id={c.id} />
        <span className="tag">
          {p?.enrolled[c.id] ? pct + "%" : words.courseNew}
        </span>
      </div>
      <h2>{c.title}</h2>
      <small>{c.description}</small>
      <div className="meta">
        <BookOpen />
        {c.lessons.length} {words.courseLesson} <Clock3 />≈{" "}
        {c.lessons.length * 6} {words.courseMinutes}
      </div>
      {p?.enrolled[c.id] && <Bar value={pct} />}
      <strong>
        {pct === 100
          ? words.courseReview
          : p?.enrolled[c.id]
            ? words.courseContinue
            : words.courseStart}{" "}
        <ArrowRight size={16} />
      </strong>
    </button>
  );
}
export function CatalogPreview({
  message,
  lang,
}: {
  message: string;
  lang: Lang;
}) {
  const list = useLoad(() => courses(lang)),
    [selected, set] = useState<Course>();
  return (
    <main className="academy preview">
      <Logo />
      <section className="banner">
        <div>
          <span className="eyebrow">QADAM ACADEMY</span>
          <h1>{dict[lang].studyPick}</h1>
          <p>{message}</p>
          <a className="cta" href="https://t.me/qadamuzaibot">
            Telegram <ArrowRight />
          </a>
        </div>
        <Summit />
      </section>
      {selected ? (
        <article className="panel">
          <button className="soft" onClick={() => set(undefined)}>
            ← {dict[lang].studyAll}
          </button>
          <h1>{selected.title}</h1>
          <p>{selected.description}</p>
          <h2>{dict[lang].studyUnits}</h2>
          {(selected.units ?? selected.levels).map((v, i) => (
            <div className="choice" key={v}>
              <b>{i + 1}</b>
              {v}
            </div>
          ))}
        </article>
      ) : (
        <div className="cards">
          {list.data?.map((c) => (
            <Card
              lang={lang}
              c={c}
              key={c.id}
              open={() => {
                set(c);
                scrollTo(0, 0);
              }}
            />
          ))}
        </div>
      )}
      {list.error && <button onClick={list.reload}>{dict[lang].retry}</button>}
    </main>
  );
}
type Screen =
  | "tutor"
  | "mine"
  | "home"
  | "courses"
  | "path"
  | "badges"
  | "profile"
  | "intro"
  | "quiz"
  | "score"
  | "lesson"
  | "words";
const screens: Screen[] = ["home", "path", "courses", "tutor", "profile"];
export default function Academy() {
  const { user, go, t, lang } = useApp();
  const labels = [
    t("studyHome"),
    t("studyRoadShort"),
    t("studyCourses"),
    t("studyTutorShort"),
    t("profile"),
  ];
  const load = useLoad(async () => {
    const [items, p] = await Promise.all([courses(lang), profile()]);
    return { items, p };
  });
  const entry = new URLSearchParams(location.search).get("qadam");
  const [screen, show] = useState<Screen>(() => {
      switch (entry) {
        case "courses":
        case "mentor":
          return "mine";
        case "explore":
          return "courses";
        case "badges":
          return "badges";
        case "profile":
        case "goal":
        case "notifications":
          return "profile";
        default:
          return "home";
      }
    }),
    [course, choose] = useState(""),
    [lid, pick] = useState(""),
    [level, setLevel] = useState(1);
  const [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [quiz, answer] = useState<string[]>([]);
  const running = useRef(false);
  const move = (s: Screen) => {
    show(s);
    fail("");
    window.scrollTo(0, 0);
  };
  const back = () =>
    move(
      screen === "lesson" || screen === "words"
        ? "path"
        : screen === "quiz" || screen === "score"
          ? "intro"
          : screen === "intro"
            ? "courses"
            : "home",
    );
  useEffect(() => {
    const btn = webApp()?.BackButton;
    if (!btn) return;
    if (screen === "home") btn.hide();
    else btn.show();
    btn.onClick(back);
    return () => btn.offClick(back);
  }, [screen]);
  const launched = useRef(false);
  const [mentor, setMentor] = useState(entry === "mentor");
  useEffect(() => {
    if (!load.data || launched.current) return;
    launched.current = true;
    const { items, p } = load.data;
    if (entry === "mentor") {
      const course =
        items.find((x) => x.id === p.active && p.enrolled[x.id]) ||
        items.find((x) => p.enrolled[x.id]);
      if (course) {
        const lesson = nextLesson(course, p) || course.lessons[0];
        choose(course.id);
        pick(lesson.id);
        show("lesson");
      }
    } else if (entry === "goal" || entry === "notifications") {
      document.getElementById(entry)?.scrollIntoView({ block: "center" });
    }
  }, [load.data, entry]);
  if (load.error)
    return (
      <main className="academy">
        <Logo />
        <section className="panel">
          <BookOpen />
          <h2>{t("studyError")}</h2>
          <button onClick={load.reload}>{t("retry")}</button>
          <button className="soft" onClick={() => go({ name: "tools" })}>
            {t("studyTools")}
          </button>
        </section>
      </main>
    );
  if (!load.data)
    return (
      <main className="academy">
        <Logo />
        <div className="skeleton" />
        <div className="skeleton" />
      </main>
    );
  const { p, items } = load.data;
  const c =
    items.find((x) => x.id === (course || p.active)) ||
    items.find((x) => x.id === "python") ||
    items[0];
  const active = items.filter((x) => p.enrolled[x.id]);
  const l = c.lessons.find((x) => x.id === lid);
  const next = nextLesson(c, p);
  const today = p.days[p.today] || 0;
  const action: Action = async (action, params = {}) => {
    if (running.current) return;
    running.current = true;
    wait(true);
    fail("");
    try {
      const result = await send({ action, course: c.id, ...params });
      if (result.state) load.setData({ items, p: result.state });
      return result;
    } catch (e) {
      const code = codeOf(e);
      if (code === "lesson_changed") void load.reload();
      fail(code === "runner_unavailable" ? t("studyOffline") : t("studyError"));
    } finally {
      running.current = false;
      wait(false);
    }
  };
  function select(x: Course, intro = false) {
    choose(x.id);
    setLevel(p.enrolled[x.id] || 1);
    move(intro || !p.enrolled[x.id] ? "intro" : "path");
  }
  function play(x: Lesson) {
    pick(x.id);
    move("lesson");
  }
  async function enroll(v: number) {
    if (await action("enroll", { level: v })) move("path");
  }
  const test = p.tests[c.id],
    q = c.quiz[quiz.length];
  const count = Object.values(p.progress).filter((x) => x.done).length;
  const target =
    (screen === "home" ? active.find((x) => x.id === p.active) : undefined) ||
    (active.includes(c)
      ? c
      : active.find((x) => x.id === p.active) || active[0]);
  const recommended = target && nextLesson(target, p);
  const stats = (
    <div className="panel score">
      <div className="flex">
        <strong>{p.rank}</strong>
        <b>
          <Count n={p.xp} /> / {p.next || p.xp} XP
        </b>
      </div>
      <Bar
        value={
          p.next ? ((p.xp - p.threshold) * 100) / (p.next - p.threshold) : 100
        }
      />
    </div>
  );
  const cards = (xs: Course[]) => (
    <div className="cards">
      {xs.map((x) => (
        <Card lang={lang} key={x.id} c={x} p={p} open={() => select(x)} />
      ))}
    </div>
  );
  const streak = (
    <span className="pill flame">
      <Flame fill="#ff9c59" />
      {p.streak}
    </span>
  );
  const name = user.display_name?.split(" ")[0] || "QadamAI";
  const avatar = webApp()?.initDataUnsafe?.user?.photo_url;
  const face = (
    <span className="face">
      {avatar?.startsWith("https://") ? (
        <img src={avatar} referrerPolicy="no-referrer" alt="" />
      ) : (
        name[0]
      )}
    </span>
  );
  return (
    <main className="academy">
      {screen !== "lesson" && (
        <header className="flex">
          {screen === "home" ? (
            <Logo />
          ) : (
            <button className="back" onClick={back}>
              <ChevronLeft /> {t("navBack")}
            </button>
          )}
          <div className="lineup">
            {streak}
            <span className="pill energy">
              <Zap fill="#ffd050" />
              <Count n={p.xp} /> XP
            </span>
            <button
              className="bare"
              aria-label={t("profile")}
              onClick={() => move("profile")}
            >
              {face}
            </button>
          </div>
        </header>
      )}
      {error && (
        <button className="warn" onClick={() => fail("")}>
          {error} ×
        </button>
      )}
      <section key={screen + lid} className="scene">
        {screen === "home" && (
          <>
            <div className="flex">
              <h1>
                {t("hello")}, {name}
              </h1>
              <span className="levelTag">{p.rank}</span>
            </div>
            <section className="hero">
              <Summit />
              <div className="heroCopy">
                <small>{target ? target.title : "QADAMAI"}</small>
                <h1>
                  {target
                    ? recommended?.name || t("studyCourseDone")
                    : t("studyPick")}
                </h1>
                {target ? (
                  <div className="heroMeter">
                    <Bar
                      value={
                        (complete(target, p) * 100) / target.lessons.length
                      }
                    />
                    <strong>
                      {Math.round(
                        (complete(target, p) * 100) / target.lessons.length,
                      )}
                      %
                    </strong>
                  </div>
                ) : (
                  <p>{t("courseIntro")}</p>
                )}
                <button
                  className="cta"
                  onClick={() => {
                    if (!target) return move("courses");
                    choose(target.id);
                    if (recommended) play(recommended);
                    else move("path");
                  }}
                >
                  {target
                    ? recommended
                      ? t("studyContinue")
                      : t("studyReplay")
                    : t("exploreCourses")}
                  <ArrowRight />
                </button>
              </div>
            </section>
            <div className="dailyGrid">
              <button
                className="panel daily"
                onClick={() => {
                  move("profile");
                  requestAnimationFrame(() =>
                    document
                      .getElementById("goal")
                      ?.scrollIntoView({ block: "center" }),
                  );
                }}
              >
                <div className="flex">
                  <Goal />
                  {t("studyGoal")}
                  <ChevronRight size={16} />
                </div>
                <b>
                  {t("studyToday")} · {today}/{p.goal}
                </b>
                <Bar value={Math.min(100, (today * 100) / p.goal)} />
              </button>
              <button
                className="panel daily"
                onClick={() => move(today ? "badges" : "path")}
              >
                <div className="flex">
                  <Zap />
                  {t("studyChallenge")}
                  <ChevronRight size={16} />
                </div>
                <b>{today ? t("studyDone") : t("studyTask")}</b>
                <small>
                  {today ? "✓ " : ""}+{p.challengeXP} XP
                </small>
              </button>
            </div>
            <div className="flex">
              <h2>{active.length ? t("myCourses") : t("studyPick")}</h2>
              <button className="bare" onClick={() => move("courses")}>
                {t("studyAll")}
                <ChevronRight size={16} />
              </button>
            </div>
            {cards(active.length ? active : items)}
            <button className="panel summary" onClick={() => move("badges")}>
              <div className="lineup">
                <Trophy />
                <h2>{t("studyRecent")}</h2>
              </div>
              {p.badges.length
                ? p.badges
                    .slice(-3)
                    .reverse()
                    .map((i) => <span key={i}>{p.achievements[i]}</span>)
                : t("studyFirst")}
            </button>
          </>
        )}
        {screen === "mine" && (
          <>
            <h1>{t("myCourses")}</h1>
            {active.length ? (
              cards(active)
            ) : (
              <p>{mentor ? t("mentorIntro") : t("noCourses")}</p>
            )}
            <button className="cta" onClick={() => move("courses")}>
              {t("exploreCourses")}
            </button>
          </>
        )}
        {screen === "courses" && (
          <>
            <div className="flex">
              <h1>{t("studyAll")}</h1>
              <button className="bare" onClick={() => move("mine")}>
                {t("myCourses")}
              </button>
            </div>
            <p>{t("courseIntro")}</p>
            {cards(items)}
          </>
        )}
        {screen === "intro" && (
          <>
            <div className="banner">
              <div>
                <h1>{c.title}</h1>
                <p>{c.description}</p>
                <small>
                  {c.lessons.length} {t("courseLesson")} · {t("studyProject")}
                </small>
              </div>
              <Stamp id={c.id} />
            </div>
            <details className="panel">
              <summary>{t("studyUnits")}</summary>
              {c.lessons.map((v, i) => (
                <p key={v.id}>
                  {i + 1}. {v.name}
                </p>
              ))}
              <div className="notice">
                <b>{t("studyLater")}</b>
                <p>
                  {c.id === "security"
                    ? t("studySecuritySoon")
                    : c.id === "python"
                      ? t("studyPythonSoon")
                      : c.id === "english"
                        ? t("studyEnglishSoon")
                        : t("studyFrontendSoon")}
                </p>
              </div>
            </details>
            <h2>{t("studyChoose")}</h2>
            <p>{t("studyIntroHelp")}</p>
            {c.levels.map((v, i) => (
              <button
                className={"choice " + (level === i + 1 ? "selected" : "")}
                key={v}
                onClick={() => setLevel(i + 1)}
              >
                <b>{i + 1}</b>
                {v}
                {level === i + 1 && <Check />}
              </button>
            ))}
            <button
              className="cta"
              disabled={busy}
              onClick={() => enroll(level)}
            >
              {t("studyEnroll")} <ArrowRight />
            </button>
            <button
              className="soft"
              onClick={() => {
                answer([]);
                move("quiz");
              }}
            >
              {t("studyAssess")} · {c.quiz.length}
            </button>
            {test && (
              <button className="bare" onClick={() => move("score")}>
                {t("studyLast")} · {test.score}%
              </button>
            )}
          </>
        )}
        {screen === "quiz" && q && (
          <>
            <small>
              {c.title} · {quiz.length + 1} / {c.quiz.length}
            </small>
            <Bar value={(quiz.length / c.quiz.length) * 100} />
            <article className="panel">
              <span className="eyebrow">{q.skill}</span>
              <h1>{q.q}</h1>
              {q.answers?.map((a, i) => (
                <button
                  disabled={busy}
                  key={a}
                  className="choice"
                  onClick={async () => {
                    const all = [...quiz, a];
                    if (all.length === c.quiz.length) {
                      if (await action("assess", { answers: all }))
                        move("score");
                    } else answer(all);
                  }}
                >
                  <b>{i + 1}</b>
                  {a}
                </button>
              ))}
            </article>
            <button className="bare" onClick={() => enroll(level)}>
              {t("studySkip")}
            </button>
          </>
        )}
        {screen === "score" && test && (
          <>
            <section className="banner">
              <div>
                <h1>{test.score}%</h1>
                <strong>{c.levels[test.level - 1]}</strong>
                <p>
                  {t("studyNext")} «{c.lessons[c.starts[test.level - 1]].name}»
                </p>
              </div>
              <Trophy />
            </section>
            <article className="panel">
              {Object.entries(test.sections).map(([s, v]) => (
                <strong key={s}>
                  {s} · {v}%
                </strong>
              ))}
              <h2>{t("studyDone")}</h2>
              <p>{test.known.join(" · ") || "—"}</p>
              <h2>{t("studyReplay")}</h2>
              <p>{test.practice.join(" · ") || "—"}</p>
            </article>
            <button className="cta" onClick={() => enroll(test.level)}>
              {t("studyUse")}
            </button>
            <button className="soft" onClick={() => enroll(level)}>
              {t("studyOwn")}
            </button>
          </>
        )}
        {(screen === "path" || screen === "tutor") &&
          (!target ? (
            <article className="panel">
              <h1>{screen === "tutor" ? t("mentorTitle") : t("studyRoad")}</h1>
              <p>{screen === "tutor" ? t("mentorIntro") : t("noCourses")}</p>
              <button className="cta" onClick={() => move("courses")}>
                {t("exploreCourses")}
              </button>
            </article>
          ) : screen === "path" ? (
            <Roadmap
              course={target}
              p={p}
              active={active}
              select={select}
              play={(lesson) => {
                choose(target.id);
                play(lesson);
              }}
              words={() => {
                choose(target.id);
                move("words");
              }}
            />
          ) : (
            <>
              <div className="panel">
                <div className="lineup">
                  <Sparkles />
                  <h1>{t("mentorTitle")}</h1>
                </div>
                <p>{t("mentorOffer")}</p>
              </div>
              {active.map((x) => {
                const lesson = nextLesson(x, p) || x.lessons[0];
                return (
                  <button
                    className="panel mentorCard"
                    key={x.id}
                    onClick={() => {
                      choose(x.id);
                      setMentor(true);
                      play(lesson);
                    }}
                  >
                    <Stamp id={x.id} />
                    <span>
                      <b>{x.title}</b>
                      <small>{lesson.name}</small>
                    </span>
                    <ChevronRight />
                  </button>
                );
              })}
            </>
          ))}
        {screen === "words" && <Words c={c} p={p} action={action} />}
        {screen === "lesson" && l && (
          <Player
            key={l.id}
            mentor={mentor}
            onMentorOpened={() => setMentor(false)}
            {...{ c, l, p, action, busy }}
            exit={() => move("path")}
            next={next && next.id !== l.id ? () => play(next) : undefined}
          />
        )}
        {screen === "badges" && (
          <>
            <div className="banner">
              <div>
                <h1>{t("studyBadges")}</h1>
                <p>
                  {p.badges.length} / {p.achievements.length}
                </p>
              </div>
              <Trophy />
            </div>
            {stats}
            <div className="medals">
              {p.achievements.map((a, i) => {
                const Icon = [Star, Target, Zap, Flame, Trophy, GraduationCap][
                  i % 6
                ];
                return (
                  <div
                    key={i}
                    className={p.badges.includes(i) ? "unlocked" : ""}
                  >
                    <i>
                      <Icon />
                    </i>
                    {a}
                    <small>
                      {p.badges.includes(i) ? t("studyDone") : t("studyLocked")}
                    </small>
                  </div>
                );
              })}
            </div>
          </>
        )}
        {screen === "profile" && (
          <>
            <div className="panel">
              <div className="lineup">
                {face}
                <h1>{user.display_name}</h1>
              </div>
              <h2>
                {t("studyLessons")} · {count}　 {labels[2]} · {active.length}
              </h2>
              <button className="soft" onClick={() => move("badges")}>
                <Trophy />
                {t("studyBadges")} · {p.badges.length}/{p.achievements.length}
              </button>
              <small>{user.timezone}</small>
            </div>
            {stats}
            <div className="panel">
              <h2>{t("studyCalendar")}</h2>
              <div className="calendar">
                {Array.from({ length: 28 }, (_, i) => {
                  const d = new Date(Date.parse(p.today) + (i - 27) * 86400000)
                    .toISOString()
                    .slice(0, 10);
                  return (
                    <span
                      key={d}
                      title={d + " · " + (p.days[d] || 0)}
                      className={p.days[d] ? "lit" : ""}
                    >
                      {+d.slice(-2)}
                    </span>
                  );
                })}
              </div>
              <small>
                {t("studySeries")} {p.streak} · {t("studyBest")} {p.longest}
              </small>
              <label>
                {t("dailyLessons")}
                <select
                  id="goal"
                  value={p.goal}
                  onChange={(e) => action("goal", { level: +e.target.value })}
                >
                  {[1, 2, 3, 4, 5].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            </div>
            <div className="panel">
              <label className="check">
                <input
                  type="checkbox"
                  disabled={busy}
                  id="notifications"
                  checked={!!p.notify}
                  onChange={(e) =>
                    action("notify", { value: e.target.checked ? "yes" : "no" })
                  }
                />
                {t("telegramAwards")}
              </label>
              <button
                className="soft"
                onClick={() => go({ name: "reminders" })}
              >
                <Bell />
                {t("reminders")}
              </button>
            </div>
            <h2>{t("studyTools")}</h2>
            {(
              [
                "assistants",
                "tools",
                "plans",
                "tasks",
                "reminders",
                "settings",
                "profile",
              ] as const
            ).map((key, i) => {
              const Icon = [
                MessagesSquare,
                Sparkles,
                BookMarked,
                Check,
                Bell,
                Settings,
                UserRound,
              ][i];
              return (
                <button
                  key={key}
                  className="choice"
                  onClick={() => go({ name: key })}
                >
                  <Icon />
                  {key === "tools"
                    ? t("studyTools")
                    : key === "profile"
                      ? t("profile")
                      : t(key)}
                  <ChevronRight />
                </button>
              );
            })}
            {cards(active)}
          </>
        )}
      </section>
      {screen !== "lesson" && (
        <nav className="dock">
          {tabs.map((Icon, i) => {
            const current =
              screen === "mine"
                ? "courses"
                : screen === "badges"
                  ? "profile"
                  : screen === "words"
                    ? "path"
                    : screens.includes(screen)
                      ? screen
                      : "courses";
            return (
              <button
                key={i}
                aria-current={current === screens[i] ? "page" : undefined}
                className={current === screens[i] ? "on" : ""}
                onClick={() => move(screens[i])}
              >
                <Icon />
                {labels[i]}
              </button>
            );
          })}
        </nav>
      )}
    </main>
  );
}
function Words({ p, c, action }: { p: Profile; c: Course; action: Action }) {
  const { t } = useApp();
  const [flip, turn] = useState(false);
  const [input, set] = useState(""),
    [feedback, show] = useState("");
  const idx = c.words!.findIndex(
    (w) => (p.reviews[w.split("|")[0]]?.due || "") <= p.today,
  );
  return (
    <section className="panel">
      <CalendarDays />
      <h1>{t("studyWords")}</h1>
      {feedback && <p>{feedback}</p>}
      {idx === -1 ? (
        <p>
          {t("studyAgain")} ·{" "}
          {
            Object.values(p.reviews)
              .map((x) => x.due)
              .sort()[0]
          }
          .
        </p>
      ) : (
        <>
          <button className="flashCard" onClick={() => turn(!flip)}>
            <small>{t("studyShow")}</small>
            <h2>{c.words![idx].split("|")[flip ? 0 : 1]}</h2>
          </button>
          <input
            placeholder="English"
            value={input}
            onChange={(e) => set(e.target.value)}
          />
          <button
            className="cta"
            onClick={async () => {
              const r = await action("review", { step: idx, value: input });
              if (r) {
                turn(false);
                show(
                  (r.ok ? t("studyCorrect") : t("studyReview")) +
                    " · " +
                    r.output,
                );
                set("");
              }
            }}
          >
            {t("studyVerify")}
          </button>
        </>
      )}
    </section>
  );
}
