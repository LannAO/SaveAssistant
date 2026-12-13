// Bridge to the desktop application (pywebview). In the desktop window the
// Python side exposes window.pywebview.api (see backend save_assistant/desktop.py,
// class Bridge); in a normal browser it is absent and these helpers say so.

export type DesktopInfo = { app: string; version: string; desktop: true; data_folder: string; platform: string };

export type UpdateInfo = {
  current: string; available: boolean; latest: string | null; notes: string; page: string;
  asset_url: string | null; can_install: boolean; error: string | null;
};

type DesktopApi = {
  app_info(): Promise<DesktopInfo>;
  choose_folder(start?: string): Promise<string | null>;
  check_update(): Promise<UpdateInfo>;
  install_update(asset_url: string): Promise<{ ok: boolean; error?: string }>;
  open_url(url: string): Promise<boolean>;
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

/** Latest published version compared with this one (desktop app only). */
export async function checkUpdate(): Promise<UpdateInfo | null> {
  const api = await desktopApi();
  return api ? api.check_update() : null;
}

/** Downloads the new version; the app closes and reopens updated. */
export async function installUpdate(assetUrl: string) {
  const api = await desktopApi();
  return api ? api.install_update(assetUrl) : { ok: false, error: "not in the desktop app" };
}

export async function openUrl(url: string) {
  const api = await desktopApi();
  if (api) return api.open_url(url);
  window.open(url, "_blank", "noopener");
  return true;
}
