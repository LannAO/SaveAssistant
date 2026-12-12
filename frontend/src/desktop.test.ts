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
    } };
    expect((await desktopInfo())?.data_folder).toBe("C:/data");
    expect(await chooseFolder()).toBe("C:/FM27/exports");
  });
});
