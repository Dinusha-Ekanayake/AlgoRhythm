import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../api/client'
import { completeResponse, pendingResponse, question, result } from '../test/fixtures'
import type { EvaluateResponse } from '../types/api'
import { App } from './App'

vi.mock('../api/client', async (orig) => {
  const actual = await orig<typeof import('../api/client')>()
  return {
    ...actual,
    api: {
      categories: vi.fn(),
      knowledge: vi.fn(),
      evaluate: vi.fn(),
    },
  }
})

const mocked = vi.mocked(api)

const dataQ = question({ id: 'sort_fits_memory', step: 'data', prompt: 'Does it fit in memory?', options: [{ id: 'yes', label: 'Yes', description: '', exclusive: false }] })
const orderQ = question()

beforeEach(() => {
  vi.resetAllMocks()
  window.location.hash = ''
  mocked.categories.mockResolvedValue([
    { id: 'sorting', title: 'Sorting', description: 'Put records in order.', scope_note: 'In-memory sorting.' },
    { id: 'searching', title: 'Searching', description: 'Find things.', scope_note: 'Search.' },
  ])
})

async function startSorting() {
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: /Sorting/ }))
}

describe('finding an algorithm', () => {
  it('walks through steps, keeps answers on Back, and shows results', async () => {
    mocked.evaluate
      .mockResolvedValueOnce(pendingResponse([dataQ, orderQ]))
      .mockResolvedValueOnce(pendingResponse([{ ...dataQ, answer: 'yes' }, orderQ]))
      .mockResolvedValueOnce(pendingResponse([{ ...dataQ, answer: 'yes' }, orderQ])) // Next again after Back
      .mockResolvedValueOnce(completeResponse())
    await startSorting()

    expect(await screen.findByRole('heading', { name: 'Your data' })).toBeInTheDocument()
    const next = screen.getByRole('button', { name: /Next/ })
    expect(next).toBeDisabled()
    await userEvent.click(screen.getByRole('radio', { name: 'Yes' }))
    await userEvent.click(next)

    expect(await screen.findByRole('heading', { name: 'Existing order' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /Back/ }))
    expect(await screen.findByRole('heading', { name: 'Your data' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Yes' })).toBeChecked()

    await userEvent.click(screen.getByRole('button', { name: /Next/ }))
    await screen.findByRole('heading', { name: 'Existing order' })
    await userEvent.click(screen.getByRole('radio', { name: 'Not sure' }))
    await userEvent.click(screen.getByRole('button', { name: /Next/ }))

    expect(await screen.findByRole('heading', { name: 'Recommendation' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Timsort' })).toBeInTheDocument()
    expect(mocked.evaluate).toHaveBeenLastCalledWith('sorting', { sort_fits_memory: 'yes', sort_order: 'unknown' })
  })

  it('keeps selections and offers retry after a network error', async () => {
    mocked.evaluate
      .mockResolvedValueOnce(pendingResponse([dataQ]))
      .mockRejectedValueOnce(new ApiError('Could not reach the AlgoRhythm server.', 0))
      .mockResolvedValueOnce(completeResponse())
    await startSorting()
    await userEvent.click(await screen.findByRole('radio', { name: 'Yes' }))
    await userEvent.click(screen.getByRole('button', { name: /Next/ }))

    expect(await screen.findByText(/Could not reach/)).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Yes' })).toBeChecked()
    await userEvent.click(screen.getByRole('button', { name: /Retry/ }))
    expect(await screen.findByRole('heading', { name: 'Recommendation' })).toBeInTheDocument()
  })

  it('ignores a stale response that arrives after a newer one', async () => {
    let resolveSlow: (r: EvaluateResponse) => void = () => {}
    mocked.evaluate
      .mockReturnValueOnce(new Promise((r) => (resolveSlow = r)))
      .mockResolvedValueOnce(pendingResponse([dataQ]))
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: /Sorting/ }))
    // Return home and start again before the first request resolves.
    await userEvent.click(screen.getByRole('link', { name: /AlgoRhythm home/ }))
    await userEvent.click(await screen.findByRole('button', { name: /Sorting/ }))
    expect(await screen.findByRole('heading', { name: 'Your data' })).toBeInTheDocument()
    resolveSlow(completeResponse())
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Recommendation' })).not.toBeInTheDocument())
  })

  it('starts a new category with no answers carried over', async () => {
    mocked.evaluate.mockResolvedValue(pendingResponse([dataQ]))
    await startSorting()
    await userEvent.click(await screen.findByRole('radio', { name: 'Yes' }))
    await userEvent.click(screen.getByRole('link', { name: /AlgoRhythm home/ }))
    await userEvent.click(await screen.findByRole('button', { name: /Searching/ }))
    expect(mocked.evaluate).toHaveBeenLastCalledWith('searching', {})
  })
})

describe('results', () => {
  async function showResult(r = result()) {
    mocked.evaluate.mockResolvedValueOnce(completeResponse(r))
    await startSorting()
    await screen.findByRole('heading', { level: 2 })
  }

  it('shows unsuitable options with reasons, other options, and the rules in the details', async () => {
    await showResult()
    // Details are split into separate sections, opened one at a time.
    expect(screen.queryByText(/Quicksort is not stable\./)).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('tab', { name: /Not suitable/ }))
    expect(screen.getByRole('heading', { name: 'Not suitable for your answers' })).toBeInTheDocument()
    expect(screen.getByText(/Quicksort is not stable\./)).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: /Rules fired/ })).toBeInTheDocument()
    // The recommendation shows its confidence and the rules behind it.
    expect(screen.getAllByText('Confidence').length).toBeGreaterThan(0)
    expect(screen.getByText('SORT-S01')).toBeInTheDocument()
    expect(screen.getByText('Your data is mostly sorted.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Why this recommendation' })).toBeInTheDocument()
    expect(screen.getByText('Good to know:')).toBeInTheDocument()
    expect(screen.getByLabelText('Time and space complexity')).toHaveTextContent(/Best\s*O\(n\).*Worst\s*O\(n log n\).*Space\s*O\(n\)/)
    // Alternatives appear on request.
    const toggle = screen.getByRole('button', { name: /Show alternative solutions \(1\)/ })
    expect(document.getElementById('alternatives')).toBeNull()
    await userEvent.click(toggle)
    expect(document.getElementById('alternatives')).toHaveTextContent('Merge sort')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
  })

  it('reports conflicts without forcing a recommendation', async () => {
    await showResult(
      result({
        status: 'conflict',
        primary: [],
        conflicts: [{ rule: 'SORT-V01', reason: 'Copy needs O(n) memory.', relax: ['sort_preserve', 'sort_memory'] }],
      }),
    )
    expect(screen.getByRole('heading', { name: 'Some answers contradict each other' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /alternative solutions/ })).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /^Change:/ })).toHaveLength(2)
  })

  it('names a concrete method for cases outside the detailed rules', async () => {
    await showResult(
      result({
        status: 'unsupported',
        primary: [],
        best: null,
        unsupported: [
          {
            rule: 'ML-V02',
            reason: 'Images are not covered by the detailed rules.',
            next_steps: ['Use a vision model.'],
            advice: { name: 'Transfer learning with a pre-trained CNN', why: 'Works with few images.', also: 'Feature extractor plus logistic regression.', confidence: 0.75 },
          },
        ],
      }),
    )
    expect(screen.getByRole('heading', { name: 'Transfer learning with a pre-trained CNN' })).toBeInTheDocument()
    expect(screen.getByText('Works with few images.')).toBeInTheDocument()
    expect(screen.getByText(/Images are not covered/)).toBeInTheDocument()
    // Same layout as a normal recommendation: confidence, rules fired, alternatives.
    expect(screen.getByText('High')).toBeInTheDocument()
    expect(screen.getByText('ML-V02')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /Show alternative solutions \(1\)/ }))
    expect(screen.getByText('Feature extractor plus logistic regression.')).toBeInTheDocument()
  })

  it('still names one option when every option depends on an unsure answer', async () => {
    await showResult(
      result({
        status: 'conditional_only',
        primary: [],
        best: 'merge_sort',
        compatible: [],
        conditional: [
          { ...result().compatible[1], eligibility: 'conditional', conditions: [{ rule: 'SORT-C01', reason: 'Needs extra memory.', question: 'sort_memory' }] },
        ],
      }),
    )
    expect(screen.getByRole('heading', { name: 'Merge sort' })).toBeInTheDocument()
    expect(screen.getByText(/This assumes: Needs extra memory\./)).toBeInTheDocument()
  })

  it('lets the user edit an answer from the results', async () => {
    mocked.evaluate.mockResolvedValueOnce(completeResponse())
    await startSorting()
    await userEvent.click(await screen.findByRole('tab', { name: /Your answers/ }))
    await userEvent.click(await screen.findByRole('button', { name: /Edit answer: How ordered/ }))
    expect(await screen.findByRole('heading', { name: 'Existing order' })).toBeInTheDocument()
  })
})

describe('back button', () => {
  it('appears at the top once a category is chosen and returns to the categories', async () => {
    mocked.evaluate.mockResolvedValueOnce(pendingResponse([dataQ]))
    await startSorting()
    await screen.findByRole('heading', { name: 'Your data' })
    const back = await screen.findAllByRole('button', { name: 'All categories' })
    expect(back.length).toBeGreaterThan(0)
    await userEvent.click(back[0])
    expect(await screen.findByRole('heading', { name: 'Find the algorithm that fits.' })).toBeInTheDocument()
  })
})
