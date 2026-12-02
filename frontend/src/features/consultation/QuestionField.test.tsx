import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { question } from '../../test/fixtures'
import { QuestionField } from './QuestionField'

describe('QuestionField', () => {
  it('selects an option with the keyboard-accessible radio group', async () => {
    const onChange = vi.fn()
    render(<QuestionField question={question()} value={undefined} onChange={onChange} />)
    await userEvent.click(screen.getByRole('radio', { name: 'Mostly sorted' }))
    expect(onChange).toHaveBeenCalledWith('nearly_sorted')
  })

  it('offers "Not sure" as a first-class answer', async () => {
    const onChange = vi.fn()
    render(<QuestionField question={question()} value={undefined} onChange={onChange} />)
    await userEvent.click(screen.getByRole('radio', { name: 'Not sure' }))
    expect(onChange).toHaveBeenCalledWith('unknown')
  })

  it('explains why the question is asked', () => {
    render(<QuestionField question={question()} value={undefined} onChange={vi.fn()} />)
    expect(screen.getByText(/Why are you asking/)).toBeInTheDocument()
    expect(screen.getByText(/Adaptive sorts exploit order/)).toBeInTheDocument()
  })

  it('rejects non-numeric and out-of-range counts', async () => {
    const onChange = vi.fn()
    const q = question({ id: 'sort_size', type: 'count', options: [], min: 0, integer: true, prompt: 'How many items?' })
    render(<QuestionField question={q} value={undefined} onChange={onChange} />)
    const input = screen.getByLabelText(/Or type the number/)
    await userEvent.type(input, 'abc')
    expect(screen.getByRole('alert')).toHaveTextContent(/whole number/)
    expect(onChange).toHaveBeenLastCalledWith(null)
    await userEvent.clear(input)
    await userEvent.type(input, '1,500')
    expect(onChange).toHaveBeenLastCalledWith(1500)
  })

  it('offers size tiles that set a representative number', async () => {
    const onChange = vi.fn()
    const q = question({
      id: 'sort_size',
      type: 'count',
      options: [],
      min: 0,
      integer: true,
      presets: [{ label: 'Small', description: 'Hundreds to a few thousand', value: 2000 }],
    })
    render(<QuestionField question={q} value={undefined} onChange={onChange} number={1} />)
    await userEvent.click(screen.getByRole('radio', { name: /Small/ }))
    expect(onChange).toHaveBeenLastCalledWith(2000)
    expect(screen.getByText('1.')).toBeInTheDocument()
  })

  it('does not submit a reversed range', async () => {
    const onChange = vi.fn()
    const q = question({ id: 'sort_key_range', type: 'range', options: [], integer: true })
    render(<QuestionField question={q} value={undefined} onChange={onChange} />)
    await userEvent.type(screen.getByLabelText('Smallest key'), '10')
    await userEvent.type(screen.getByLabelText('Largest key'), '2')
    expect(screen.getByRole('alert')).toHaveTextContent(/must not exceed/)
    expect(onChange).toHaveBeenLastCalledWith(null)
  })

  it('makes an exclusive multi-select option replace the others', async () => {
    const onChange = vi.fn()
    const q = question({
      id: 'ml_preprocessing',
      type: 'multi',
      options: [
        { id: 'scale', label: 'Scale', description: '', exclusive: false },
        { id: 'none', label: 'None of these', description: '', exclusive: true },
      ],
    })
    render(<QuestionField question={q} value={['scale']} onChange={onChange} />)
    await userEvent.click(screen.getByRole('checkbox', { name: 'None of these' }))
    expect(onChange).toHaveBeenCalledWith(['none'])
  })
})
