import { useEffect, useRef, useState } from "react";
import { ErrorBox } from "../components/ui";
import { useApp } from "../hooks/context";
import { useAction, useLoad } from "../hooks/useLoad";
import { api, streamMessage } from "../services/api";
import type { Message, Suggestion } from "../types";

export default function Chat({ id, assistantKey }: { id: string; assistantKey: string }) {
  const { t, lang, assistants, user } = useApp();
  const assistant = assistants.find((a) => a.key === assistantKey);
  const history = useLoad(() => api.messages(id));
  const [pending, setPending] = useState<{ question: string; answer: string }>();
  const [text, setText] = useState("");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const sending = useAction();
  const memory = useAction();
  const end = useRef<HTMLDivElement>(null);
  const messages: Message[] = history.data ?? [];

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [history.data, pending]);

  async function send() {
    const content = text.trim();
    if (!content || sending.busy || !history.data) return;
    setText("");
    setPending({ question: content, answer: "" });
    const ok = await sending.run(async () => {
      const answer = await streamMessage(id, content, (delta) =>
        setPending((p) => p && { ...p, answer: p.answer + delta }));
      history.setData((old = []) => [...old, { id: `q-${answer.id}`, role: "user", content }, answer]);
    });
    setPending(undefined);
    if (!ok) setText(content);
  }

  return (
    <section className="chat">
      <h2>{assistant?.icon} {assistant?.title[lang]}</h2>
      {assistant?.disclaimer && <p className="notice">{assistant.disclaimer[lang]}</p>}
      <div className="messages">
        {history.data === undefined && !history.error && <p className="muted center">{t("loading")}</p>}
        <ErrorBox code={history.error} retry={history.reload} />
        {messages.map((m) => <div key={m.id} className={`bubble ${m.role}`}>{m.content}</div>)}
        {pending && <>
          <div className="bubble user">{pending.question}</div>
          <div className="bubble assistant">{pending.answer || t("loading")}</div>
        </>}
        <div ref={end} />
      </div>
      <ErrorBox code={sending.error || memory.error} />
      {user.memory_consent && messages.length > 0 && (
        <button className="link" disabled={memory.busy} onClick={() => memory.run(async () =>
          setSuggestions((await api.suggestMemories(id)).items))}>
          {memory.busy ? t("loading") : t("suggest")}
        </button>
      )}
      {suggestions.map((s) => (
        <div className="line" key={s.key}>
          <span>{s.value}</span>
          <button onClick={() => memory.run(async () => {
            await api.addMemory(s);
            setSuggestions((all) => all.filter((x) => x !== s));
          })}>{t("remember")}</button>
        </div>
      ))}
      <div className="composer">
        <textarea value={text} rows={1} maxLength={8000} placeholder={t("message")}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(); }
          }} />
        <button onClick={send} disabled={sending.busy || !text.trim()}>{t("send")}</button>
      </div>
    </section>
  );
}
