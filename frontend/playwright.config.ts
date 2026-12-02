import { defineConfig, devices } from '@playwright/test'

// Smoke tests against a running AlgoRhythm server (backend serving frontend/dist).
// Start it with:  cd backend && uvicorn app.main:app --port 8765
export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  use: { baseURL: process.env.ALGORHYTHM_URL ?? 'http://127.0.0.1:8765' },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
})
