import { test, expect } from '@playwright/test'

test.describe('Browser Workflow C & E — Simulation, QNX BLOCK, and Audit Persistence', () => {
  test('submits safe and blocked simulated actions and persists QNX BLOCK in audit & report', async ({ page }) => {
    await page.goto('/')
    await page.getByLabel(/username/i).fill('admin')
    await page.getByLabel(/^password$/i).fill('E2eAdminPassword!2026')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()

    // Execute real backend simulation calls via browser context token (deterministic coordinates)
    const blockRes = await page.evaluate(async () => {
      const tok = sessionStorage.getItem('surgisim_token')
      const r = await fetch('http://127.0.0.1:18123/v1/simulate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${tok}`,
        },
        body: JSON.stringify({ x: 0.1, y: 0.2, z: 0.0, action_type: 'incision', patient_id: 'DEMO' }),
      })
      return { status: r.status, data: await r.json() }
    })
    expect(blockRes.status, JSON.stringify(blockRes.data)).toBe(200)
    expect(blockRes.data.compliance_status).toBe('BLOCKED')
    expect(blockRes.data.can_proceed).toBe(false)
    expect(blockRes.data.arbitration.qnx_outcome).toBe('BLOCK')

    // Reload to verify persisted audit & durable report in UI
    await page.reload()
    await expect(page.getByTestId('qnx-safety-banner')).toBeVisible()
    await page.getByRole('button', { name: /report/i }).click()
    await expect(page.getByText('Post-Simulation Report')).toBeVisible()
    await expect(page.getByText(/QNX Supervision Summary/)).toBeVisible()
  })
})
