import { test, expect } from '@playwright/test'

test.describe('Browser Workflow — Audit Dashboard & System Diagnostics', () => {
  test('displays System Health diagnostics for admin role', async ({ page }) => {
    await page.goto('/')
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()

    await page.getByRole('button', { name: /system health/i }).click()
    await expect(page.getByText(/System Health & Telemetry/i)).toBeVisible()
    await expect(page.getByText(/Recent System & Security Events/i)).toBeVisible()
  })
})
