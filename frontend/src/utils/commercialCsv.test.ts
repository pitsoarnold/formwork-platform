import { describe, expect, it } from 'vitest'

import type { CommercialRecord } from '../api/types'
import { buildCommercialRegisterCsv } from './commercialCsv'

const record: CommercialRecord = {
  id: 'record-1',
  project_id: 'project-1',
  stage: 'variation',
  status: 'submitted',
  predecessor_id: 'instruction-1',
  title: 'Variation, "north wing"',
  description: 'Additional structural steel',
  amount: '12500.00',
  currency: 'ZAR',
  due_date: '2026-12-31',
  payment_reference: null,
  paid_at: null,
  created_by_user_id: 'user-1',
  created_at: '2026-12-10T12:00:00Z',
  updated_at: '2026-12-10T12:00:00Z',
}

describe('buildCommercialRegisterCsv', () => {
  it('exports linked commercial data as quoted UTF-8 CSV', () => {
    const csv = buildCommercialRegisterCsv([record])

    expect(csv.startsWith('\uFEFF"Record ID","Stage"')).toBe(true)
    expect(csv).toContain('"Variation, ""north wing"""')
    expect(csv).toContain('"instruction-1","12500.00","ZAR"')
    expect(csv.endsWith('\r\n')).toBe(true)
  })

  it('neutralizes spreadsheet formulas in user-controlled text fields', () => {
    const csv = buildCommercialRegisterCsv([
      { ...record, title: '\t=HYPERLINK("https://example.test")' },
    ])

    expect(csv).toContain(
      `"'\t=HYPERLINK(""https://example.test"")"`,
    )
  })
})
