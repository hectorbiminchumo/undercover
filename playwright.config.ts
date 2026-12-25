import { defineConfig } from "@playwright/test";

// The tests have their own ports and database, so they never touch the queue
// that `npm run dev` is using.
const BACKEND_URL = "http://127.0.0.1:8001";
const DASHBOARD_URL = "http://localhost:5174";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: DASHBOARD_URL },
  webServer: [
    {
      command:
        "uv run -m backend.seed && uv run -m uvicorn backend.main:app --port 8001",
      env: { UNDERCOVER_DB: "e2e/undercover.db" },
      url: `${BACKEND_URL}/api/health`,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      env: { BACKEND_URL },
      url: DASHBOARD_URL,
    },
  ],
});
