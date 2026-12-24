import { useEffect, useState } from "react";
import { api } from "./api";

type Assistant = { key: string; title: Record<string, string>; description: Record<string, string> };
type ChatMessage = { id?: string; role: string; content: string };
const labels: Record<string, Record<string, string>> = {
  ru: { home: "Ваши AI-помощники", tasks: "Мои задачи", input: "Напишите сообщение…", send: "Отправить", choose: "Начать диалог", loading: "Загрузка…", noTasks: "Пока нет задач", error: "Ошибка" },
  uz: { home: "AI yordamchilaringiz", tasks: "Vazifalarim", input: "Xabar yozing…", send: "Yuborish", choose: "Suhbatni boshlash", loading: "Yuklanmoqda…", noTasks: "Hozircha vazifalar yo'q", error: "Xatolik" },
  en: { home: "Your AI assistants", tasks: "My tasks", input: "Write a message…", send: "Send", choose: "Start conversation", loading: "Loading…", noTasks: "No tasks yet", error: "Error" },
};

export default function App() {
  const [lang, setLang] = useState("ru");
  const [assistants, setAssistants] = useState<Assistant[]>([]);
  const [conversationId, setConversationId] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [tasks, setTasks] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const t = labels[lang];

  useEffect(() => {
    window.Telegram?.WebApp?.ready();
    window.Telegram?.WebApp?.expand();
    api.assistants().then((x) => setAssistants(x.items)).catch((e) => setError(e.message));
    api.tasks().then((x) => setTasks(x.items)).catch(() => {});
  }, []);

  async function selectAssistant(key: string) {
    setBusy(true); setError("");
    try {
      const conv = await api.createConversation(key);
      setConversationId(conv.id);
      setMessages([]);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function send() {
    if (!text.trim() || !conversationId || busy) return;
    const value = text.trim();
    setText("");
    setMessages((old) => [...old, { role: "user", content: value }]);
    setBusy(true); setError("");
    try {
      const result = await api.send(conversationId, value, lang);
      setMessages((old) => [...old, { role: "assistant", content: result.assistant_message.content }]);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function addTask() {
    const title = window.prompt("Название задачи");
    if (!title?.trim()) return;
    try {
      const task = await api.createTask(title.trim());
      setTasks((old) => [task, ...old]);
    } catch (e) { setError((e as Error).message); }
  }

  return <main className="shell">
    <header className="top">
      <div className="brand"><div className="logo">Q</div><div><strong>QadamAI</strong><small>AI life platform</small></div></div>
      <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Language">
        <option value="uz">UZ</option><option value="ru">RU</option><option value="en">EN</option>
      </select>
    </header>
    {error && <div className="error">{t.error}: {error}</div>}
    <section className="hero">
      <span className="eyebrow">YOUR NEXT STEP STARTS HERE</span>
      <h1>{t.home}</h1>
      <p>Bir qadam oldinga. Один шаг ближе. One step forward.</p>
    </section>
    {!conversationId ? <section className="assistant-grid">
      {assistants.map((a) => <button className="assistant-card" key={a.key} onClick={() => selectAssistant(a.key)} disabled={busy}>
        <span className="card-icon">{({general:"✨",career:"💼",education:"🎓",moving:"🏠",business:"🚀",legal:"⚖️",safety:"🛡️"} as Record<string,string>)[a.key] || "🤖"}</span>
        <strong>{a.title[lang] || a.title.en}</strong>
        <small>{a.description[lang] || a.description.en}</small>
        <span className="arrow">↗</span>
      </button>)}
    </section> : <section className="chat">
      <button className="back" onClick={() => setConversationId("")}>← {t.home}</button>
      <div className="messages">{messages.map((m, i) => <div key={i} className={`bubble ${m.role}`}>{m.content}</div>)}
        {busy && <div className="bubble assistant">{t.loading}</div>}
      </div>
      <div className="composer"><input value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} placeholder={t.input} /><button onClick={send} disabled={busy}>{t.send}</button></div>
    </section>}
    <section className="tasks">
      <div className="section-head"><h2>{t.tasks}</h2><button onClick={addTask}>+ Add</button></div>
      {tasks.length === 0 ? <p className="muted">{t.noTasks}</p> : tasks.map((task) => <div className="task" key={task.id}><span>○</span>{task.title}</div>)}
    </section>
    <footer>QadamAI · Built to help you move forward</footer>
  </main>;
}
