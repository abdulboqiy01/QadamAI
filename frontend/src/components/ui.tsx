import type { ReactNode } from "react";
import { useApp } from "../hooks/context";
import { errorText } from "../i18n";

export function ErrorBox({ code, retry }: { code: string; retry?: () => void }) {
  const { lang, t } = useApp();
  if (!code) return null;
  return (
    <div className="error" role="alert">
      <span>{errorText(code, lang)}</span>
      {retry && <button className="link" onClick={retry}>{t("retry")}</button>}
    </div>
  );
}

/** Единые состояния загрузки, ошибки и пустого списка. */
export function Loaded<T>(props: {
  data: T | undefined; error: string; retry: () => void; children: (data: T) => ReactNode;
}) {
  const { t } = useApp();
  if (props.error) return <ErrorBox code={props.error} retry={props.retry} />;
  if (props.data === undefined) return <p className="muted center">{t("loading")}</p>;
  if (Array.isArray(props.data) && props.data.length === 0) return <p className="muted center">{t("empty")}</p>;
  return <>{props.children(props.data)}</>;
}
