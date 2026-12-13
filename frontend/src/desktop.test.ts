import { chooseFolder, desktopInfo } from "./desktop";

describe("desktop bridge", () => {
  afterEach(() => { delete window.pywebview; });
  it("is absent in a normal browser", async () => {
    expect(await desktopInfo()).toBeNull();
    expect(await chooseFolder()).toBeNull();
  }, 10000);
  it("uses window.pywebview.api in the desktop app", async () => {
    window.pywebview = { api: {
      app_info: async () => ({ app: "Save Assistant", version: "0.1.0", desktop: true, data_folder: "C:/data", platform: "win32" }),
      choose_folder: async () => "C:/FM27/exports",
    } as never };
    expect((await desktopInfo())?.data_folder).toBe("C:/data");
    expect(await chooseFolder()).toBe("C:/FM27/exports");
  });
});

describe("desktop updates", () => {
  afterEach(() => { delete window.pywebview; });
  it("reports and installs a newer version through the bridge", async () => {
    const { checkUpdate, installUpdate } = await import("./desktop");
    const calls: string[] = [];
    window.pywebview = { api: {
      app_info: async () => ({ app: "Save Assistant", version: "0.2.0", desktop: true, data_folder: "C:/data", platform: "win32" }),
      choose_folder: async () => null,
      check_update: async () => ({ current: "0.2.0", available: true, latest: "0.3.0", notes: "- x", page: "https://github.com/x", asset_url: "https://dl/a.exe", can_install: true, error: null }),
      install_update: async (u: string) => { calls.push(u); return { ok: true }; },
      open_url: async () => true,
    } };
    expect((await checkUpdate())?.latest).toBe("0.3.0");
    expect((await installUpdate("https://dl/a.exe")).ok).toBe(true);
    expect(calls).toEqual(["https://dl/a.exe"]);
  });
});
