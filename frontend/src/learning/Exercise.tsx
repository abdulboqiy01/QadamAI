import { useEffect, useState } from "react";
import { Check, Volume2, Undo2 } from "lucide-react";
import { useApp } from "../hooks/context";
import type { Step } from "./model";
export function Listening({ phrase }: { phrase: string }) {
  const { t } = useApp();
  const [failed, unavailable] = useState(
    !window.speechSynthesis || !window.SpeechSynthesisUtterance,
  );
  const [reveal, set] = useState(false);
  useEffect(() => () => window.speechSynthesis?.cancel(), []);
  return (
    <div className="audioTask">
      {!failed && (
        <button
          className="soft"
          onClick={() => {
            const speech = new SpeechSynthesisUtterance(phrase);
            speech.lang = "en-US";
            speech.rate = 0.85;
            speech.onerror = (e) => {
              if (!["interrupted", "canceled"].includes(e.error))
                unavailable(true);
            };
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(speech);
          }}
        >
          <Volume2 />
          {t("studyListen")}
        </button>
      )}
      {failed && <small>{t("studyMissing")}</small>}
      {reveal || failed ? (
        <blockquote>{phrase}</blockquote>
      ) : (
        <button className="bare" onClick={() => set(true)}>
          {t("studyScript")}
        </button>
      )}
    </div>
  );
}
export default function Exercise({
  step,
  value,
  update,
}: {
  step: Step;
  value: string;
  update: (v: string) => void;
}) {
  const { t } = useApp();
  const picked = value ? value.split("|") : [];
  const order = step.type === "order",
    match = step.type === "match",
    multi = step.type === "multi";
  if (step.answers)
    return (
      <>
        {multi && <small>{t("studyChooseMany")}</small>}
        {(order || match) && (
          <div className="tokens">
            {match
              ? ["book", "pen", "desk"].map((w, i) => (
                  <span key={w}>
                    {w} → {picked[i] || "…"}
                  </span>
                ))
              : picked.length
                ? picked.map((s, i) => <span key={i}>{s}</span>)
                : t("studyArrange")}
            <button
              className="bare"
              disabled={!picked.length}
              aria-label={t("navBack")}
              onClick={() => update(picked.slice(0, -1).join("|"))}
            >
              <Undo2 />
            </button>
          </div>
        )}
        <div
          className={
            step.type === "boolean" ? "binary" : order ? "tokens" : "answers"
          }
        >
          {step.answers.map((a, i) => {
            const selected = picked.includes(a);
            return (
              <button
                className={"choice " + (selected ? "selected" : "")}
                aria-pressed={selected}
                key={a}
                onClick={() =>
                  update(
                    order || match || multi
                      ? (selected
                          ? picked.filter((v) => v !== a)
                          : [...picked, a]
                        ).join("|")
                      : a,
                  )
                }
              >
                {!order && <b>{multi ? (selected ? "✓" : "□") : i + 1}</b>}
                {a}
                {selected && !multi && <Check />}
              </button>
            );
          })}
        </div>
      </>
    );
  if (step.type === "writing")
    return (
      <>
        <textarea
          rows={6}
          value={value}
          onChange={(e) => update(e.target.value)}
          placeholder={t("studyWrite")}
        />
        <small>
          {value.trim().split(/\s+/).filter(Boolean).length} /{" "}
          {step.minWords || 10}
        </small>
      </>
    );
  return (
    <input
      className={step.type === "fill" ? "blank" : ""}
      autoComplete="off"
      value={value}
      onChange={(e) => update(e.target.value)}
      placeholder={t("studyAnswer")}
    />
  );
}
