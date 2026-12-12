// Starts the backend for the e2e suite with a fresh database.
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const dir = mkdtempSync(join(tmpdir(), "save-assistant-e2e-"));
const backend = resolve(import.meta.dirname, "..", "..", "backend");
const child = spawn(process.env.PYTHON || "python",
  ["-m", "save_assistant.cli", "serve", "--port", "8765"],
  {
    cwd: backend, stdio: "inherit",
    env: { ...process.env, SAVE_ASSISTANT_DATABASE_URL: `sqlite:///${join(dir, "e2e.db")}`,
      SAVE_ASSISTANT_AI_PROVIDER: "" },
  });
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => child.kill(sig));
child.on("exit", (code) => process.exit(code ?? 0));
