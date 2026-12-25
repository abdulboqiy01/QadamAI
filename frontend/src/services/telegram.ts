type BackButton = { show(): void; hide(): void; onClick(cb: () => void): void; offClick(cb: () => void): void };
type WebApp = {
  initData: string; ready(): void; expand(): void; BackButton: BackButton;
  initDataUnsafe?: { user?: { language_code?: string; photo_url?: string; username?: string } };
  showConfirm?: (message: string, cb: (ok: boolean) => void) => void;
  isVersionAtLeast?: (v: string) => boolean;
};
declare global { interface Window { Telegram?: { WebApp?: WebApp } } }

export const webApp = () => window.Telegram?.WebApp;
export const initData = () => webApp()?.initData ?? "";

export function confirmAction(message: string): Promise<boolean> {
  const app = webApp();
  if (app?.showConfirm && app.isVersionAtLeast?.("6.2")) {
    return new Promise((resolve) => app.showConfirm!(message, resolve));
  }
  return Promise.resolve(window.confirm(message));
}
