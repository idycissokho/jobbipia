import { defineConfig, devices } from "@playwright/test";

const PORT = 3100;
const PORT_API = 8110;

export default defineConfig({
  testDir: "e2e",
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  use: { baseURL: `http://localhost:${PORT}`, trace: "retain-on-failure", serviceWorkers: "block" },
  projects: [
    // la taille de la maquette mobile
    { name: "mobile", use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } } },
    { name: "bureau", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
  ],
  webServer: [
    { command: `node e2e/fausse-api.ts ${PORT_API}`, port: PORT_API },
    {
      command: `npm run build && npm run start -- -p ${PORT}`,
      port: PORT,
      timeout: 180_000,
      env: { API_URL: `http://127.0.0.1:${PORT_API}`, NEXT_TELEMETRY_DISABLED: "1" },
    },
  ],
});
