import { test, expect } from '@playwright/test'

test.describe('Browser Workflow B & F — Session Management and Isolation', () => {
  test('creates, switches, and isolates sessions between users', async ({ page, request }) => {
    await page.goto('/')
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    await page.getByRole('button', { name: /^sessions$/i }).click()
    await expect(page.getByLabel(/synthetic organ/i)).toContainText('Liver (2 zones)')
    await page.getByLabel(/new session id/i).fill('E2E-BRAIN-1')
    await page.getByLabel(/synthetic organ/i).selectOption('brain')
    await page.getByRole('button', { name: /create session/i }).click()

    await expect(page.getByText('E2E-BRAIN-1').first()).toBeVisible()

    // Cross-user isolation: researcher_b token cannot access admin's E2E-BRAIN-1
    const loginB = await request.post('http://127.0.0.1:18123/v1/token', {
      form: { username: 'researcher_b', password: 'ResearcherBPass!2026' },
    })
    expect(loginB.status()).toBe(200)
    const tokB = (await loginB.json()).access_token
    const forbidden = await request.get('http://127.0.0.1:18123/v1/sessions/E2E-BRAIN-1', {
      headers: { Authorization: `Bearer ${tokB}` },
    })
    expect(forbidden.status()).toBe(403)
  })
})
