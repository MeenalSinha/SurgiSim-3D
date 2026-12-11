import { test, expect } from '@playwright/test'

test.describe('Browser Workflow D — QNX Safety Banner & Fail-Closed States', () => {
  test('displays fail-closed banner when backend reports QNX unavailable', async ({ page }) => {
    await page.goto('/')
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    // Simulate health endpoint returning QNX UNAVAILABLE to verify UI never shows green
    await page.route('**/v1/health', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          status: 'degraded',
          liveness: 'alive',
          readiness: 'degraded',
          qnx_bridge: { enabled: true, connected: false, supervisor_health: 'UNAVAILABLE' },
        }),
      })
    })
    await page.reload()
    const banner = page.getByTestId('qnx-safety-banner')
    await expect(banner).toHaveAttribute('data-qnx-state', 'UNAVAILABLE')
    await expect(banner).toContainText('QNX SAFETY SUPERVISION UNAVAILABLE')
  })
})
