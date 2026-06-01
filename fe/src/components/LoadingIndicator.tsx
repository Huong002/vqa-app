"use client"

interface Props {
  /** A short message to show alongside the spinner. */
  label?: string
}

/** Minimal full-width loading indicator used during uploads. */
export function LoadingIndicator({ label }: Props) {
  return (
    <div className="flex flex-col items-center gap-3 py-16">
      <span className="h-8 w-8 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
      {label && (
        <p className="text-sm text-gray-500 dark:text-zinc-400">{label}</p>
      )}
    </div>
  )
}
