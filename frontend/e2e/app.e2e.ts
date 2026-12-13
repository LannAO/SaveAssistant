import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const fixtures = resolve(import.meta.dirname, "fixtures");
const mapping = JSON.parse(readFileSync(resolve(fixtures, "token-mapping.json"), "utf8"));

function watchErrors(page: Page) {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    // 404s for documents that were never recorded are expected and handled by the UI.
    if (m.type() === "error" && !m.text().includes("404")) errors.push(m.text());
  });
  return errors;
}

// The interface defaults to Portuguese. The first two tests pin English (the
// source language); the real-export test runs in Portuguese and switches language.
const english = (page: Page) => page.addInitScript(() => localStorage.setItem("lang", "en"));

test("create a save, import a token table and visit every page", async ({ page, request }) => {
  await english(page);
  const errors = watchErrors(page);
  expect((await request.post("/api/mappings", { data: mapping })).ok()).toBeTruthy();

  await page.goto("/");
  await page.fill('input[placeholder="Save name"]', `e2e-${Date.now()}`);
  await page.click('button:has-text("Create")');
  await expect(page.locator("h1", { hasText: "Dashboard" })).toBeVisible();

  await page.click('nav >> text="Imports"');
  await page.click("text=Advanced: upload with a manual mapping");
  await page.setInputFiles("details input[type=file]", resolve(fixtures, "tokens.csv"));
  await page.fill("details input[type=date]", "2030-01-01");
  await page.click('details button:has-text("Upload")');
  await page.click('button:has-text("Apply mapping & import")');
  await expect(page.getByText(/Import report/)).toBeVisible();
  await expect(page.getByText(/Imported 3/)).toBeVisible();
  await expect(page.getByTestId("monitor-summary")).toContainText("2 new");

  await page.click('nav >> text="Squad"');
  await expect(page.getByText("label-1").first()).toBeVisible();
  await page.click('nav >> text="Performance"');
  await expect(page.locator("h1", { hasText: "Performance" })).toBeVisible();

  for (const label of ["Scouting", "Tactics", "Identity & Plan", "Decisions", "Sporting Director"]) {
    await page.click(`nav >> text="${label}"`);
    await expect(page.locator("main h1")).toBeVisible();
  }

  await page.click('nav >> text="Priorities"');
  await expect(page.getByText(/Contract of label-1/)).toBeVisible();
  await expect(page.getByText(/Contract of label-2/)).toBeVisible();

  await page.click('nav >> text="Squad"');
  await page.locator("tr", { hasText: "label-2" }).click();
  await expect(page.locator("main h1", { hasText: "label-2" })).toBeVisible();

  expect(errors).toEqual([]);
});

test("rejects a non-CSV upload with an explicit message", async ({ page }) => {
  await english(page);
  await page.goto("/");
  await page.fill('input[placeholder="Save name"]', `e2e-bad-${Date.now()}`);
  await page.click('button:has-text("Create")');
  await page.click('nav >> text="Imports"');
  await page.click("text=Advanced: upload with a manual mapping");
  await page.setInputFiles("details input[type=file]", {
    name: "page.html", mimeType: "text/html", buffer: Buffer.from("<html><body><table></table></body></html>"),
  });
  await page.click('details button:has-text("Upload")');
  await expect(page.getByText("This file is an HTML export.", { exact: false })).toBeVisible();
  await expect(page.getByText("page.html")).toHaveCount(0);
});

const REAL = resolve(import.meta.dirname, "..", "..", "backend", "tests", "fixtures", "real",
  "fm27_pt_recrutamento_base_de_dados");

test("quick-imports the real FM27 recruitment export and works with it in Scouting", async ({ page }) => {
  // The format is recognised by the built-in mapping installed at startup: one step, no manual mapping.
  const errors = watchErrors(page);
  await page.goto("/");
  await page.getByTestId("save-name").fill(`e2e-real-${Date.now()}`);
  await page.getByTestId("save-create").click();
  await expect(page.locator("h1", { hasText: "Painel" })).toBeVisible();
  await expect(page.getByTestId("getting-started")).toBeVisible();
  await page.click('nav >> text="Importações"');
  await page.setInputFiles('[data-testid="quick-file"]', `${REAL}.csv`);
  await page.getByTestId("quick-date").fill("2026-07-01");
  await page.getByTestId("quick-import").click();
  await expect(page.getByTestId("quick-result")).toContainText("171 jogadores importados como");

  await page.click('button:has-text("Abrir observação")');
  await expect(page.locator("main h1", { hasText: "Observação" })).toBeVisible();
  await page.getByTestId("scout-search").fill("Auzmendi");
  // Values from the real file: Agustín Auzmendi, PL (C), 4,9M € - 9M €.
  const row = page.getByTestId("scout-row").filter({ hasText: "Agustín Auzmendi" });
  await expect(row).toContainText("4,9–9 M €");
  await row.getByTestId("mark-target").click();
  await expect(row.getByTestId("mark-target")).toHaveClass(/is-on/);

  // The mark survives a reload; the profile opens from the row.
  await page.reload();
  await page.click('button[role=tab]:has-text("Alvo")');
  await expect(page.getByTestId("scout-row")).toHaveCount(1);
  await page.getByTestId("scout-row").click();
  await expect(page.locator("main h1", { hasText: "Agustín Auzmendi" })).toBeVisible();
  await expect(page.getByTestId("profile-mark-target")).toHaveClass(/is-on/);

  // Switching to English reloads the page in English and keeps the save.
  await page.getByTestId("lang").first().selectOption("en");
  await page.click('nav >> text="Scouting"');
  await page.getByTestId("scout-search").fill("Auzmendi");
  await expect(page.getByTestId("scout-row").first()).toContainText("4.9–9 M €");
  expect(errors).toEqual([]);
});
