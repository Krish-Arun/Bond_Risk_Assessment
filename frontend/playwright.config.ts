import { defineConfig } from "@playwright/test";
export default defineConfig({
  use: { channel: "msedge", baseURL: "http://127.0.0.1:5173" },
  webServer: [
    {
      command:
        "..\\.venv\\Scripts\\python.exe ../backend/manage.py runserver 127.0.0.1:8000 --noreload",
      url: "http://127.0.0.1:8000/api/v1/health/",
      reuseExistingServer: true,
    },
    {
      command: "npm run dev -- --host 127.0.0.1",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
    },
  ],
});

