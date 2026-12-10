import type { CommercialRecord } from '../api/types'

const headers = [
  'Record ID',
  'Stage',
  'Status',
  'Title',
  'Description',
  'Predecessor ID',
  'Amount',
  'Currency',
  'Due Date',
  'Payment Reference',
  'Paid At',
  'Created At',
]

function csvCell(value: string | null): string {
  const text = value ?? ''
  const safeText = /^\s*[=+\-@]/.test(text) ? `'${text}` : text
  return `"${safeText.replaceAll('"', '""')}"`
}

export function buildCommercialRegisterCsv(
  records: CommercialRecord[],
): string {
  const rows = records.map((record) =>
    [
      record.id,
      record.stage,
      record.status,
      record.title,
      record.description,
      record.predecessor_id,
      record.amount,
      record.currency,
      record.due_date,
      record.payment_reference,
      record.paid_at,
      record.created_at,
    ]
      .map(csvCell)
      .join(','),
  )

  return `\uFEFF${[headers.map(csvCell).join(','), ...rows].join('\r\n')}\r\n`
}

export function downloadCommercialRegisterCsv(
  records: CommercialRecord[],
  projectReference: string,
): void {
  const safeReference =
    projectReference
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '') || 'project'
  const blob = new Blob([buildCommercialRegisterCsv(records)], {
    type: 'text/csv;charset=utf-8',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${safeReference}-commercial-register.csv`
  link.style.display = 'none'
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 0)
}
