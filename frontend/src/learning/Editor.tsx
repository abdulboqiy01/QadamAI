import { useApp } from "../hooks/context";
import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { html } from "@codemirror/lang-html";
import { oneDark } from "@codemirror/theme-one-dark";
import { useEffect, useState } from "react";
import { Play, RotateCcw } from "lucide-react";

const langs = { python: [python()], web: [html()] };
export default function Editor({
  code,
  change,
  starter,
  web,
  run,
  loading,
  enabled,
}: {
  code: string;
  change: (s: string) => void;
  starter: string;
  web: boolean;
  run: () => void;
  loading: boolean;
  enabled: boolean;
}) {
  const { t } = useApp();
  const [preview, set] = useState(""),
    [visible, toggle] = useState(false);
  useEffect(() => {
    if (!web) return;
    const tid = setTimeout(() => set(code), 450);
    return () => clearTimeout(tid);
  }, [web, code]);
  return (
    <div className="studio">
      <div className="lineup">
        <button className="soft" onClick={() => toggle(false)}>
          {web ? "HTML · CSS · JS" : "main.py"}
        </button>
        {web && (
          <button className="soft" onClick={() => toggle(true)}>
            {t("studyPreview")}
          </button>
        )}
        <button
          className="bare"
          onClick={() => {
            change(starter);
            toggle(false);
          }}
        >
          <RotateCcw /> {t("studyReset")}
        </button>
      </div>
      <div className={"panes " + (visible ? "showPreview" : "")}>
        <div className="source">
          <CodeMirror
            value={code}
            theme={oneDark}
            height="240px"
            extensions={web ? langs.web : langs.python}
            onChange={change}
            indentWithTab
          />
        </div>
        {web && (
          <iframe
            title={t("studyPreview")}
            sandbox="allow-scripts"
            referrerPolicy="no-referrer"
            allow="camera 'none'; microphone 'none'; geolocation 'none'; clipboard-read 'none'; clipboard-write 'none'"
            srcDoc={`<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'; frame-src 'none'; worker-src 'none'"><style>body{font:16px system-ui;padding:10px}</style>${preview}`}
          />
        )}
      </div>
      {!web &&
        (enabled ? (
          <button className="soft" disabled={loading} onClick={run}>
            <Play />
            {loading ? "…" : t("studyRun")}
          </button>
        ) : (
          <div className="notice">{t("studyOffline")}</div>
        ))}
    </div>
  );
}
