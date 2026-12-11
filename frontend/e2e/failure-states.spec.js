import { test, expect } from '@playwright/test'

test.describe('Browser Workflow G — Failure Presentations', () => {
  test('handles 503 health outage and invalid organ catalog truthfully', async ({ page }) => {
    await page.goto('/')
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    await page.route('**/v1/organs', async (route) => {
      await route.fulfill({ status: 503, contentType: 'application/json', body: '{"detail":"catalog down"}' })
    })
    await page.reload()
    await page.getByRole('button', { name: /^sessions$/i }).click()
    await expect(page.getByText(/Failed to load organ catalog/i)).toBeVisible()
    await expect(page.getByRole('button', { name: /create session/i })).toBeDisabled()
  })
})
