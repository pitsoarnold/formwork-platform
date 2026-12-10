type StatusBadgeProps = {
  status: string
  label?: string
}

export function StatusBadge({ status, label }: StatusBadgeProps) {
  const displayLabel = label ?? status.replaceAll('_', ' ')

  return (
    <span className={`status-badge status-badge-${status}`}>
      {displayLabel}
    </span>
  )
}
