"use client"

import type { ChatEntry } from "@/src/lib/types"

interface Props {
  entry: ChatEntry
  isLast: boolean
}

/** A single question-answer pair rendered as two aligned bubbles. */
export function ChatMessage({ entry, isLast }: Props) {
  return (
    <div
      className={[
        "flex flex-col gap-1.5",
        isLast ? "" : "pb-3",
        "animate-fade-in",
      ].join(" ")}
    >
      {/* Question (user, right-aligned) */}
      <div className="flex justify-end">
        <span className="max-w-[85%] rounded-2xl rounded-br-md bg-blue-600 px-4 py-2 text-sm text-white">
          {entry.question}
        </span>
      </div>

      {/* Answer (assistant, left-aligned) */}
      <div className="flex justify-start">
        <div className="max-w-[85%] rounded-2xl rounded-bl-md bg-gray-100 px-4 py-2 text-sm text-gray-800 dark:bg-zinc-800 dark:text-zinc-100">
          <p>{entry.answer}</p>
          {entry.confidence !== null && (
            <p className="mt-1 text-[11px] text-gray-400 dark:text-zinc-500">
              độ tin cậy: {(entry.confidence * 100).toFixed(0)}%
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
