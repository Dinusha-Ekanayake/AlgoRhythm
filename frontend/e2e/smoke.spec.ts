import { expect, test } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => sessionStorage.clear())
  await page.goto('/')
})

test('home shows the three categories and labelled demo scenarios', async ({ page }) => {
  await expect(page.getByRole('heading', { name: 'Find the algorithm that fits.' })).toBeVisible()
  for (const name of ['Sorting', 'Searching & Pathfinding', 'Machine Learning']) {
    await expect(page.getByRole('button', { name: new RegExp(name) }).first()).toBeVisible()
  }
  await expect(page.getByText(/Fictional presets/)).toBeVisible()
})

test('a full sorting consultation by keyboard reaches an explained recommendation', async ({ page }) => {
  await page.getByRole('button', { name: /^Sorting.*Start consultation/ }).click()
  await expect(page.getByRole('heading', { name: 'Your data' })).toBeVisible()
  await page.getByRole('button', { name: 'About 5,000' }).click()
  await page.getByRole('radio', { name: 'Yes, it fits in memory' }).check({ force: true })
  await page.getByRole('radio', { name: /Array or array-backed list/ }).check({ force: true })
  await page.getByRole('radio', { name: /Custom comparable records/ }).check({ force: true })
  await page.keyboard.press('Tab')
  await page.getByRole('button', { name: /Next/ }).press('Enter')

  await expect(page.getByRole('heading', { name: 'Existing order' })).toBeVisible()
  await page.getByRole('radio', { name: /Mostly sorted/ }).check({ force: true })
  await page.getByRole('button', { name: /Next/ }).click()

  await expect(page.getByRole('heading', { name: 'Requirements' })).toBeVisible()
  const radios = ['Required', 'Not sure', 'Up to about one extra copy: O(n)', 'Sort in place; the original may change']
  const groups = page.locator('fieldset')
  for (let i = 0; i < radios.length; i++) {
    await groups.nth(i).getByRole('radio', { name: radios[i], exact: true }).check({ force: true })
  }
  await page.getByRole('button', { name: /Next/ }).click()
  await page.getByRole('radio', { name: /Use a well-tested library sort/ }).check({ force: true })
  await page.getByRole('button', { name: /Next/ }).click()

  await expect(page.getByRole('heading', { name: 'Recommendation', exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Timsort' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Why not the others?' })).toBeVisible()
  await expect(page.getByText(/is not stable in its documented variant/).first()).toBeVisible()
  await page.getByText('Reasoning trace').click()
  await expect(page.getByText(/Conflict resolution on the agenda/)).toBeVisible()
})

test('a demo scenario with negative weights excludes Dijkstra', async ({ page }) => {
  await page.getByRole('button', { name: /Transport costs with refunds/ }).click()
  await expect(page.getByRole('heading', { name: /Bellman-Ford/ }).first()).toBeVisible()
  await expect(page.getByText(/Standard Dijkstra's algorithm assumes no negative edge costs/)).toBeVisible()
})

test('an unsupported ML modality is explained honestly', async ({ page }) => {
  await page.getByRole('button', { name: /Paddy leaf photos/ }).click()
  await expect(page.getByRole('heading', { name: 'Outside what this system supports' })).toBeVisible()
  await expect(page.getByText(/covers tabular data only/)).toBeVisible()
})

test('the knowledge explorer lists provisional rules', async ({ page }) => {
  await page.getByRole('link', { name: 'Knowledge base' }).click()
  await expect(page.getByRole('heading', { name: 'Knowledge base' })).toBeVisible()
  await expect(page.getByRole('cell', { name: 'SORT-E01' })).toBeVisible()
  await expect(page.getByText('provisional').first()).toBeVisible()
})

test('no horizontal overflow on the results page', async ({ page }) => {
  await page.getByRole('button', { name: /School results portal/ }).click()
  await expect(page.getByRole('heading', { name: 'Recommendation', exact: true })).toBeVisible()
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
})
