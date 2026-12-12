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
  await page.setInputFiles("input[type=file]", resolve(fixtures, "tokens.csv"));
  await page.fill("input[type=date]", "2030-01-01");
  await page.click('button:has-text("Upload")');
  await page.click('button:has-text("Apply mapping & import")');
  await expect(page.getByText(/Import report/)).toBeVisible();
  await expect(page.getByText(/Imported 3/)).toBeVisible();
  await expect(page.getByTestId("monitor-summary")).toContainText("2 new");

  await page.click('nav >> text="Squad"');
  await expect(page.getByText("label-1").first()).toBeVisible();
  await page.click('nav >> text="Performance"');
  await expect(page.locator("h1", { hasText: "Performance" })).toBeVisible();

  for (const label of ["Recruitment", "Tactics", "Identity & Plan", "Decisions", "Sporting Director"]) {
    await page.click(`nav >> text="${label}"`);
    await expect(page.locator("main h1")).toBeVisible();
  }

  await page.click('nav >> text="Priorities"');
  await expect(page.getByText(/Contract of label-1/)).toBeVisible();
  await expect(page.getByText(/Contract of label-2/)).toBeVisible();

  await page.click('nav >> text="Squad"');
  await page.click('a:has-text("label-2")');
  await expect(page.getByText("label-2").first()).toBeVisible();

  expect(errors).toEqual([]);
});

test("rejects a non-CSV upload with an explicit message", async ({ page }) => {
  await english(page);
  await page.goto("/");
  await page.fill('input[placeholder="Save name"]', `e2e-bad-${Date.now()}`);
  await page.click('button:has-text("Create")');
  await page.click('nav >> text="Imports"');
  await page.setInputFiles("input[type=file]", {
    name: "page.html", mimeType: "text/html", buffer: Buffer.from("<html><body><table></table></body></html>"),
  });
  await page.click('button:has-text("Upload")');
  await expect(page.getByText("This file is an HTML export.", { exact: false })).toBeVisible();
  await expect(page.getByText("page.html")).toHaveCount(0);
});

const REAL = resolve(import.meta.dirname, "..", "..", "backend", "tests", "fixtures", "real",
  "fm27_pt_recrutamento_base_de_dados");

test("imports the real FM27 recruitment export and shows it in Recruitment", async ({ page, request }) => {
  const errors = watchErrors(page);
  const realMapping = JSON.parse(readFileSync(`${REAL}.mapping.json`, "utf8"));
  const created = await request.post("/api/mappings", { data: realMapping });
  expect(created.ok()).toBeTruthy();

  await page.goto("/");
  await page.getByTestId("save-name").fill(`e2e-real-${Date.now()}`);
  await page.getByTestId("save-create").click();
  await expect(page.locator("h1", { hasText: "Painel" })).toBeVisible();
  await page.click('nav >> text="Importações"');
  await page.setInputFiles("input[type=file]", `${REAL}.csv`);
  await page.locator("main select").first().selectOption("scouting");
  await page.fill("input[type=date]", "2026-07-01");
  await page.click('button:has-text("Enviar")');
  await page.click('button:has-text("Aplicar mapeamento e importar")');
  await expect(page.getByText(/Importadas 171 · Rejeitadas 0/)).toBeVisible();

  await page.click('nav >> text="Contratações"');
  await page.click('button:has-text("Buscar")');
  // Values from the real file: Agustín Auzmendi, PL (C), 4,9M € - 9M €, 500 € - 625 € p/s.
  const row = page.locator("tr", { hasText: "Agustín Auzmendi" });
  await expect(row).toContainText("4.900.000–9.000.000");
  await expect(row).toContainText("500–625");
  await expect(row).toContainText("Conhecimento do olheiro: Completa");

  // Switching to English reloads the page in English and keeps the save.
  await page.getByTestId("lang").first().selectOption("en");
  await expect(page.locator("main h1", { hasText: "Recruitment" })).toBeVisible();
  await page.click('button:has-text("Search")');
  await expect(page.locator("tr", { hasText: "Agustín Auzmendi" })).toContainText("4,900,000–9,000,000");
  expect(errors).toEqual([]);
});
