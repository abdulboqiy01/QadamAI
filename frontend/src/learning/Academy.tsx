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
  LockKeyhole,
  Star,
  Goal,
  Settings,
  Clock3,
  Target,
  GraduationCap,
  Play,
  Sparkles,
  CalendarDays,
  MessagesSquare,
  Bell,
  BookMarked,
} from "lucide-react";
import { useLoad, codeOf } from "../hooks/useLoad";
import { useApp } from "../hooks/context";
import { webApp } from "../services/telegram";
import { Buddy, Stamp } from "./Art";
import {
  courses,
  profile,
  send,
  complete,
  route,
  nextLesson,
  type Action,
  type Course,
  type Profile,
  type Lesson,
} from "./model";
import Player from "./Player";

const tabs = [House, BookOpen, Map, Trophy, UserRound];
const labels = {
  ru: ["Главная", "Курсы", "Мой путь", "Награды", "Профиль"],
  en: ["Home", "Courses", "Learn", "Awards", "Profile"],
  uz: ["Asosiy", "Kurslar", "Yo‘lim", "Yutuqlar", "Profil"],
};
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
export function CatalogPreview({ message }: { message: string }) {
  const list = useLoad(courses),
    [selected, set] = useState<Course>();
  return (
    <main className="academy preview">
      <Logo />
      <section className="banner">
        <div>
          <span className="eyebrow">QADAM ACADEMY</span>
          <h1>Чему научимся сегодня?</h1>
          <p>{message}</p>
          <a className="cta" href="https://t.me/qadamuzaibot">
            Открыть в Telegram <ArrowRight />
          </a>
        </div>
        <Buddy mood="wave" />
      </section>
      {selected ? (
        <article className="panel">
          <button className="soft" onClick={() => set(undefined)}>
            ← Все курсы
          </button>
          <h1>{selected.title}</h1>
          <p>{selected.description}</p>
          {selected.lessons.map((l, i) => (
            <details key={l.id}>
              <summary>
                {i + 1}. {l.name}
              </summary>
              <p>{l.body}</p>
              <pre>{l.example}</pre>
            </details>
          ))}
        </article>
      ) : (
        <div className="cards">
          {list.data?.map((c) => (
            <Card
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
      {list.error && <button onClick={list.reload}>Обновить каталог</button>}
    </main>
  );
}
type Screen =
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
const screens: Screen[] = ["home", "courses", "path", "badges", "profile"];
export default function Academy() {
  const { user, go, t, lang } = useApp();
  const load = useLoad(async () => {
    const [items, p] = await Promise.all([courses(), profile()]);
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
          <Buddy mood="think" />
          <h2>Не удалось открыть курсы</h2>
          <button onClick={load.reload}>Попробовать снова</button>
          <button className="soft" onClick={() => go({ name: "tools" })}>
            Мои инструменты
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
      fail(
        (
          {
            runner_unavailable: "Исполнитель Python не подключён.",
            rate_limited: "Слишком много запросов. Подожди минуту.",
            lesson_changed: "Прогресс обновился. Открой урок ещё раз.",
            invalid_input:
              "Проверь формат ответа. Не отправляй ключи и пароли.",
            ai_unavailable: "Наставник временно недоступен.",
          } as Record<string, string>
        )[code] || "Не удалось выполнить запрос. Попробуй снова.",
      );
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
  const target = active.includes(c) ? c : active[0];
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
  const name = user.display_name?.split(" ")[0] || "друг";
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
            aria-label="Профиль"
            onClick={() => move("profile")}
          >
            {face}
          </button>
        </div>
      </header>
      {error && (
        <button className="warn" onClick={() => fail("")}>
          {error} ×
        </button>
      )}
      <section key={screen + lid} className="scene">
        {screen === "home" && (
          <>
            <div className="flex greet">
              <h1>
                {lang === "en" ? "Hi" : lang === "uz" ? "Salom" : "Привет"},{" "}
                {name}!
              </h1>
              <span className="rank">
                <Star fill="#ffce5b" />
                {p.rank}
              </span>
            </div>
            <section className="banner">
              <div>
                <span className="eyebrow">
                  {recommended ? "СЛЕДУЮЩИЙ УРОК" : "ТВОЙ ПУТЬ"}
                </span>
                <h1>
                  {recommended?.name ||
                    (active.length
                      ? "Выбери новую цель"
                      : "Начни с одного шага")}
                </h1>
                <p>
                  {recommended
                    ? target.title + " · 6 мин"
                    : "Короткие уроки, практика и личный наставник."}
                </p>
                <button
                  className="cta"
                  onClick={() => {
                    if (recommended) {
                      choose(target.id);
                      play(recommended);
                    } else move("courses");
                  }}
                >
                  {recommended ? "Продолжить" : "Выбрать курс"}
                  <ArrowRight />
                </button>
              </div>
              <Buddy mood="wave" />
            </section>
            <div className="daily">
              <button className="panel" onClick={() => move("profile")}>
                <span className="tileicon">
                  <Goal />
                </span>
                <div>
                  <strong>Цель на день</strong>
                  <small>
                    {today} из {p.goal} уроков
                  </small>
                  <Bar value={(today * 100) / p.goal} />
                </div>
              </button>
              <button
                className="panel"
                onClick={() => (target ? select(target) : move("courses"))}
              >
                <span className="tileicon sun">
                  <Zap />
                </span>
                <div>
                  <strong>Задание дня</strong>
                  <small>
                    {today ? "Выполнено · +25 XP" : "Пройди урок · +25 XP"}
                  </small>
                </div>
              </button>
            </div>
            <div className="flex">
              <h2>{active.length ? "Мои курсы" : "Выбери направление"}</h2>
              <button className="bare" onClick={() => move("courses")}>
                Все курсы <ChevronRight />
              </button>
            </div>
            {cards(active.length ? active : items)}
            {stats}
            <button className="panel flex" onClick={() => move("badges")}>
              <Trophy />
              {p.badges.length
                ? p.achievements[p.badges.at(-1)!]
                : "Первый урок откроет награду"}
              <ChevronRight />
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
            <button onClick={() => move("courses")}>
              {t("exploreCourses")}
            </button>
          </>
        )}
        {screen === "courses" && (
          <>
            <h1>{labels[lang][1]}</h1>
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
                <small>{c.lessons.length} уроков · итоговый проект</small>
              </div>
              <Buddy mood="think" />
            </div>
            <h2>Что ты уже умеешь?</h2>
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
              Начать с этого уровня <ArrowRight />
            </button>
            <button
              className="soft"
              onClick={() => {
                answer([]);
                move("quiz");
              }}
            >
              Проверить уровень · {c.quiz.length} вопросов
            </button>
            {test && (
              <button className="bare" onClick={() => move("score")}>
                Последняя оценка · {test.score}%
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
              Пропустить тест
            </button>
          </>
        )}
        {screen === "score" && test && (
          <>
            <section className="banner">
              <div>
                <h1>{test.score}%</h1>
                <strong>{c.levels[test.level - 1]}</strong>
                <p>Начни с «{c.lessons[c.starts[test.level - 1]].name}»</p>
              </div>
              <Buddy mood="win" />
            </section>
            <article className="panel">
              {Object.entries(test.sections).map(([s, v]) => (
                <strong key={s}>
                  {s} · {v}%
                </strong>
              ))}
              <h2>Получилось</h2>
              <p>{test.known.join(" · ") || "Всё впереди!"}</p>
              <h2>Повторить</h2>
              <p>{test.practice.join(" · ") || "Можно перейти к практике"}</p>
              <small>Приблизительная оценка, не сертификат.</small>
            </article>
            <button className="cta" onClick={() => enroll(test.level)}>
              Принять рекомендацию
            </button>
            <button className="soft" onClick={() => enroll(level)}>
              Оставить свой выбор
            </button>
          </>
        )}
        {screen === "path" &&
          (!active.length ? (
            <>
              <h1>Мой путь</h1>
              <div className="banner">
                <div>Добавь курс, чтобы открыть первый урок.</div>
                <Buddy />
              </div>
              {cards(items)}
            </>
          ) : (
            <>
              <div className="lineup scroll">
                {active.map((x) => (
                  <button
                    className={x === target ? "cta" : "soft"}
                    key={x.id}
                    onClick={() => select(x)}
                  >
                    {x.title}
                  </button>
                ))}
              </div>
              <div className="panel">
                <div className="flex">
                  <h1>{target.title}</h1>
                  <button
                    aria-label="Сменить уровень"
                    className="soft"
                    onClick={() => select(target, true)}
                  >
                    <Settings />
                  </button>
                </div>
                <small>
                  {target.levels[p.enrolled[target.id] - 1]} ·{" "}
                  {complete(target, p)}/{target.lessons.length}
                </small>
                <Bar
                  value={(complete(target, p) * 100) / target.lessons.length}
                />
                {target.words && (
                  <button
                    className="soft"
                    onClick={() => {
                      choose(target.id);
                      move("words");
                    }}
                  >
                    Повторить слова
                  </button>
                )}
              </div>
              {!recommended && (
                <h2>Курс пройден! Уроки доступны для повторения.</h2>
              )}
              <div className="road">
                {route(target, p).map((x, i, all) => {
                  const a = p.progress[x.id],
                    live = x === recommended,
                    locked = !a?.done && !live;
                  return (
                    <div key={x.id}>
                      {all[i - 1]?.level !== x.level && (
                        <h3>
                          Блок {x.level} · {target.levels[x.level - 1]}
                        </h3>
                      )}
                      <button
                        className={
                          "node " + (live ? "live" : a?.done ? "passed" : "")
                        }
                        disabled={locked}
                        onClick={() => {
                          choose(target.id);
                          play(x);
                        }}
                      >
                        <i>
                          {locked ? (
                            <LockKeyhole />
                          ) : live ? (
                            <Play fill="white" />
                          ) : a?.perfect ? (
                            <Star fill="white" />
                          ) : (
                            <Check />
                          )}
                        </i>
                        <div>
                          {x.name}
                          <small>
                            {locked
                              ? "После урока «" + all[i - 1]?.name + "»"
                              : live
                                ? a
                                  ? "Продолжить"
                                  : "Начать"
                                : a?.perfect
                                  ? "Освоено"
                                  : "Пройдено"}
                          </small>
                        </div>
                      </button>
                    </div>
                  );
                })}
              </div>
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
                <h1>{labels[lang][3]}</h1>
                <p>
                  {p.badges.length} из {p.achievements.length} открыто
                </p>
              </div>
              <Buddy mood="congrats" />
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
                      {p.badges.includes(i) ? "Получено" : "Закрыто"}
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
              <small>{user.timezone}</small>
              <h2>
                {count} уроков · {active.length} курсов · {p.badges.length}{" "}
                наград
              </h2>
            </div>
            {stats}
            <div className="panel">
              <h2>Активность за 28 дней</h2>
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
                Серия: {p.streak} · Рекорд: {p.longest}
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
                Напомнить об учёбе
              </button>
            </div>
            <h2>Мои инструменты</h2>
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
                    ? "AI-планировщик"
                    : key === "profile"
                      ? "Управление аккаунтом"
                      : t(key)}
                  <ChevronRight />
                </button>
              );
            })}
            {cards(active)}
          </>
        )}
      </section>
      <nav className="dock">
        {tabs.map((Icon, i) => (
          <button
            key={i}
            className={
              (screens.indexOf(screen) < 0 ? 2 : screens.indexOf(screen)) === i
                ? "on"
                : ""
            }
            onClick={() => {
              if (i === 2) choose(p.active);
              move(screens[i]);
            }}
          >
            <Icon />
            {labels[lang][i]}
          </button>
        ))}
      </nav>
    </main>
  );
}
function Words({ p, c, action }: { p: Profile; c: Course; action: Action }) {
  const [input, set] = useState(""),
    [feedback, show] = useState("");
  const idx = c.words!.findIndex(
    (w) => (p.reviews[w.split("|")[0]]?.due || "") <= p.today,
  );
  return (
    <section className="panel">
      <CalendarDays />
      <h1>Карточки</h1>
      {feedback && <p>{feedback}</p>}
      {idx === -1 ? (
        <p>
          На сегодня всё. Следующее повторение —{" "}
          {
            Object.values(p.reviews)
              .map((x) => x.due)
              .sort()[0]
          }
          .
        </p>
      ) : (
        <>
          <h2>{c.words![idx].split("|")[1]}</h2>
          <input
            placeholder="Напиши по-английски"
            value={input}
            onChange={(e) => set(e.target.value)}
          />
          <button
            className="cta"
            onClick={async () => {
              const r = await action("review", { step: idx, value: input });
              if (r) {
                show((r.ok ? "Верно! " : "Запомни: ") + r.output);
                set("");
              }
            }}
          >
            Проверить
          </button>
        </>
      )}
    </section>
  );
}
