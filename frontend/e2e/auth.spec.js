import { test, expect } from '@playwright/test'

test.describe('Browser Workflow A — Authentication', () => {
  test('requires explicit login, restores session on reload, and clears state on logout', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible()

    // Invalid login rejected cleanly
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('wrong-password')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByRole('alert')).toBeVisible()

    // Valid login
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    // Reload preserves authenticated session via sessionStorage token
    await page.reload()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    // Logout clears session & returns to LoginView
    await page.getByRole('button', { name: /logout/i }).click()
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible()
  })
})
