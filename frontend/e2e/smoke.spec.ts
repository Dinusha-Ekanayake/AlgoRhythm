import { expect, test, type Page } from '@playwright/test'

/** Opens the results for a backend preset by restoring its answers, as a returning session would. */
async function openPreset(page: Page, presetId: string) {
  const preset = await (await page.request.get(`/api/scenarios/${presetId}`)).json()
  await page.evaluate((p) => {
    sessionStorage.setItem(
      'algorhythm.consultation.v1',
      JSON.stringify({ category: p.category, answers: p.answers, step: null, history: [], phase: 'results' }),
    )
  }, preset)
  await page.reload()
}

test.beforeEach(async ({ page }) => {
  await page.goto('/')
  await page.evaluate(() => sessionStorage.clear())
  await page.goto('/')
})

test('home shows the three categories', async ({ page }) => {
  await expect(page.getByRole('heading', { name: 'Find the algorithm that fits.' })).toBeVisible()
  for (const name of ['Sorting', 'Searching & Pathfinding', 'Machine Learning']) {
    await expect(page.getByRole('button', { name: new RegExp(name) }).first()).toBeVisible()
  }
  await expect(page.getByText(/Demonstration scenarios/)).toHaveCount(0)
})

test('a full sorting consultation by keyboard reaches an explained recommendation', async ({ page }) => {
  await page.getByRole('button', { name: /^Sorting.*Start consultation/ }).click()
  await expect(page.getByRole('heading', { name: 'Your data' })).toBeVisible()
  await page.getByRole('button', { name: 'About 5,000' }).click()
  await page.getByRole('radio', { name: /Yes, it loads without problems/ }).check({ force: true })
  await page.getByRole('radio', { name: /In a normal list or array/ }).check({ force: true })
  await page.getByRole('radio', { name: /Several fields or my own rule/ }).check({ force: true })
  await page.keyboard.press('Tab')
  await page.getByRole('button', { name: /Next/ }).press('Enter')

  await expect(page.getByRole('heading', { name: 'Current order' })).toBeVisible()
  await page.getByRole('radio', { name: /Almost in order already/ }).check({ force: true })
  await page.getByRole('button', { name: /Next/ }).click()

  await expect(page.getByRole('heading', { name: 'What you need' })).toBeVisible()
  const radios = [/^Yes, that must happen/, /^Not sure/, /^Enough for a second copy of the data/, /^No, the sorted version can replace it/]
  const groups = page.locator('fieldset')
  for (let i = 0; i < radios.length; i++) {
    await groups.nth(i).getByRole('radio', { name: radios[i] }).check({ force: true })
  }
  await page.getByRole('button', { name: /Next/ }).click()
  await page.getByRole('radio', { name: /Just use what my language already provides/ }).check({ force: true })
  await page.getByRole('button', { name: /Next/ }).click()

  await expect(page.getByRole('heading', { name: 'Recommendation', exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Timsort' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Not suitable' })).toBeVisible()
  await expect(page.getByText(/is not stable in its documented variant/).first()).toBeVisible()
  await page.getByText('More details').click()
  await expect(page.getByRole('heading', { name: 'Reasoning trace' })).toBeVisible()
  await expect(page.getByText(/The system applied \d+ rules/)).toBeVisible()
})

test('the first step offers a way back to the categories', async ({ page }) => {
  await page.getByRole('button', { name: /^Sorting.*Start consultation/ }).click()
  await expect(page.getByRole('heading', { name: 'Your data' })).toBeVisible()
  await page.getByRole('button', { name: 'All categories' }).click()
  await expect(page.getByRole('heading', { name: 'Find the algorithm that fits.' })).toBeVisible()
})

test('negative edge weights exclude Dijkstra', async ({ page }) => {
  await openPreset(page, 'search-toll-refunds')
  await expect(page.getByRole('heading', { name: /Bellman-Ford/ }).first()).toBeVisible()
  await expect(page.getByText(/Standard Dijkstra's algorithm assumes no negative edge costs/)).toBeVisible()
})

test('an unsupported ML modality is explained honestly', async ({ page }) => {
  await openPreset(page, 'ml-leaf-images')
  await expect(page.getByRole('heading', { name: 'Outside what this system covers' })).toBeVisible()
  await expect(page.getByText(/covers tabular data only/)).toBeVisible()
})

test('the knowledge explorer lists provisional rules', async ({ page }) => {
  await page.getByRole('link', { name: 'Knowledge base' }).click()
  await expect(page.getByRole('heading', { name: 'Knowledge base' })).toBeVisible()
  await expect(page.getByRole('cell', { name: 'SORT-E01' })).toBeVisible()
  await expect(page.getByText('provisional').first()).toBeVisible()
})

test('no horizontal overflow on the results page', async ({ page }) => {
  await openPreset(page, 'sort-exam-results')
  await expect(page.getByRole('heading', { name: 'Recommendation', exact: true })).toBeVisible()
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
})
