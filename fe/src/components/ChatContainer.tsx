"use client"

import { useEffect, useRef } from "react"
import type { ChatEntry } from "@/src/lib/types"
import { ChatMessage } from "./ChatMessage"

interface Props {
  entries: ChatEntry[]
  busy: boolean
}

export function ChatContainer({ entries, busy }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [entries])

  if (entries.length === 0 && !busy) {
    return (
      <div className="flex flex-1 items-center justify-center text-center text-sm text-gray-400 dark:text-zinc-500">
        <p>Upload an image to start asking questions.</p>
      </div>
    )
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto px-3 py-4">
      {entries.map((e, i) => (
        <ChatMessage key={`${e.timestamp}-${i}`} entry={e} isLast={i === entries.length - 1 && !busy} />
      ))}

      {busy && (
        <div className="flex justify-start pt-1">
          <span className="h-5 w-5 animate-pulse rounded-full bg-blue-500/40" />
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
