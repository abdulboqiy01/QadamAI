import {
  Check,
  ChevronRight,
  Flag,
  LockKeyhole,
  Play,
  RotateCcw,
  Settings,
  BookOpen,
} from "lucide-react";
import { useApp } from "../hooks/context";
import {
  complete,
  nextLesson,
  route,
  type Course,
  type Lesson,
  type Profile,
} from "./model";
import { Stamp } from "./Art";

export default function Roadmap({
  course: c,
  p,
  active,
  select,
  play,
  words,
}: {
  course: Course;
  p: Profile;
  active: Course[];
  select: (x: Course, intro?: boolean) => void;
  play: (l: Lesson) => void;
  words: () => void;
}) {
  const { t } = useApp();
  const path = route(c, p),
    next = nextLesson(c, p),
    n = complete(c, p),
    pct = Math.round((100 * n) / path.length);
  const units: Lesson[][] = [];
  for (const l of path) {
    if (units.at(-1)?.[0].level !== l.level || l.project) units.push([]);
    units.at(-1)!.push(l);
  }
  return (
    <>
      <div className="switches">
        {active.map((x) => (
          <button
            key={x.id}
            aria-pressed={x.id === c.id}
            onClick={() => select(x)}
          >
            {x.title}
          </button>
        ))}
      </div>
      <article className="panel overview">
        <div className="flex">
          <div className="lineup">
            <Stamp id={c.id} />
            <h1>{c.title}</h1>
          </div>
          <button
            className="bare"
            aria-label={t("studyChoose")}
            onClick={() => select(c, true)}
          >
            <Settings />
          </button>
        </div>
        <p>{c.description}</p>
        <div className="flex">
          <b>
            {t("studyLevel")} {p.enrolled[c.id]} · {pct}%
          </b>
          <small>
            {n}/{path.length} · {t("studyRemain")} {path.length - n}
          </small>
        </div>
        <div className="meter">
          <i style={{ width: pct + "%" }} />
        </div>
        {c.words && (
          <button className="soft" onClick={words}>
            <BookOpen />
            {t("studyWords")}
          </button>
        )}
        {next ? (
          <button className="cta" onClick={() => play(next)}>
            {t("studyContinue")} <ChevronRight />
          </button>
        ) : (
          <b>{t("studyCourseDone")}</b>
        )}
      </article>
      <div className="journey">
        {units.map((unit, u) => {
          const passed = unit.filter((l) => p.progress[l.id]?.done).length;
          return (
            <section className="unitBox" key={unit[0].id}>
              <div className="unitHeader">
                <div>
                  <small>
                    {t("studyUnit")} {String(u + 1).padStart(2, "0")}
                  </small>
                  <h2>
                    {unit[0].project
                      ? t("studyProject")
                      : (c.units ?? c.levels)[unit[0].level - 1]}
                  </h2>
                </div>
                <b>
                  {passed === unit.length && <Check size={16} />} {passed}/
                  {unit.length}
                </b>
              </div>
              {unit.map((l, i) => {
                const done = p.progress[l.id]?.done,
                  current = next?.id === l.id,
                  Icon = done
                    ? Check
                    : current
                      ? l.project
                        ? Flag
                        : Play
                      : LockKeyhole;
                const offset = [0, 28, 46, 28][i % 4],
                  end = [28, 46, 28, 0][i % 4];
                return (
                  <button
                    key={l.id}
                    className={
                      "waypoint " +
                      (current ? "current" : done ? "visited" : "future")
                    }
                    disabled={!current && !done}
                    aria-current={current ? "step" : undefined}
                    onClick={() => play(l)}
                  >
                    {i < unit.length - 1 && (
                      <svg
                        className="connector"
                        viewBox="0 0 110 100"
                        preserveAspectRatio="none"
                        aria-hidden
                      >
                        <path
                          d={`M${30 + offset} 0 C${30 + offset} 56 ${30 + end} 44 ${30 + end} 100`}
                          stroke="currentColor"
                          strokeWidth="4"
                          fill="none"
                          strokeDasharray={done ? "none" : "6 5"}
                        />
                      </svg>
                    )}
                    <span className="disc" style={{ marginLeft: offset }}>
                      <Icon size={22} />
                    </span>
                    <span className="wayLabel">
                      <small>
                        {String(path.indexOf(l) + 1).padStart(2, "0")}{" "}
                        {current
                          ? " · " + t("studyNext")
                          : done
                            ? " · " + t("studyDone")
                            : ""}
                      </small>
                      {l.name}
                    </span>
                    {current ? (
                      <ChevronRight />
                    ) : done ? (
                      <RotateCcw size={16} />
                    ) : null}
                  </button>
                );
              })}
            </section>
          );
        })}
      </div>
    </>
  );
}
