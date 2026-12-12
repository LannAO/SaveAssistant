// Bridge to the desktop application (pywebview). In the desktop window the
// Python side exposes window.pywebview.api (see backend save_assistant/desktop.py,
// class Bridge); in a normal browser it is absent and these helpers say so.

export type DesktopInfo = { app: string; version: string; desktop: true; data_folder: string; platform: string };

type DesktopApi = {
  app_info(): Promise<DesktopInfo>;
  choose_folder(start?: string): Promise<string | null>;
};

declare global {
  interface Window { pywebview?: { api: DesktopApi } }
}

/** Resolves with the bridge once pywebview has injected it, or null outside the desktop app. */
export function desktopApi(timeoutMs = 3000): Promise<DesktopApi | null> {
  if (window.pywebview?.api) return Promise.resolve(window.pywebview.api);
  return new Promise((resolve) => {
    const done = () => resolve(window.pywebview?.api ?? null);
    window.addEventListener("pywebviewready", done, { once: true });
    setTimeout(done, timeoutMs);
  });
}

export async function desktopInfo(): Promise<DesktopInfo | null> {
  const api = await desktopApi();
  return api ? api.app_info() : null;
}

/** Native folder picker of the user's computer (desktop app only). */
export async function chooseFolder(start?: string): Promise<string | null> {
  const api = await desktopApi();
  return api ? api.choose_folder(start) : null;
}
