"use client"

import { type FormEvent, useCallback, useRef } from "react"

interface Props {
  onSubmit: (question: string) => void
  disabled: boolean
  placeholder?: string
}

export function QuestionInput({
  onSubmit,
  disabled,
  placeholder = "Ask a question about this image…",
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null)

  const handleSubmit = useCallback(
    (e: FormEvent) => {
      e.preventDefault()
      const val = inputRef.current?.value.trim()
      if (!val) return
      onSubmit(val)
      if (inputRef.current) inputRef.current.value = ""
    },
    [onSubmit],
  )

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-2">
      <input
        ref={inputRef}
        type="text"
        disabled={disabled}
        placeholder={placeholder}
        className="flex-1 rounded-xl border border-gray-300 bg-white px-4 py-2.5 text-sm outline-none transition-colors placeholder:text-gray-400 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 disabled:opacity-50 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100 dark:placeholder:text-zinc-500 dark:focus:border-blue-400"
      />
      <button
        type="submit"
        disabled={disabled}
        className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white transition-colors hover:bg-blue-700 disabled:opacity-50"
      >
        {/* Send icon */}
        <svg
          className="h-4 w-4"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M5 12h14M12 5l7 7-7 7"
          />
        </svg>
      </button>
    </form>
  )
}
