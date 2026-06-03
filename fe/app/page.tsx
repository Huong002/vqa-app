"use client"

import { useCallback, useRef, useState } from "react"

import { ImageUploader } from "@/src/components/ImageUploader"
import { ChatContainer } from "@/src/components/ChatContainer"
import { QuestionInput } from "@/src/components/QuestionInput"
import { useVQA } from "@/src/hooks/useVQA"

export default function Home() {
  const { state, upload, ask, reset } = useVQA()
  const [initialQuestions] = useState<string[]>([
    "Describe this image in detail.",
  ])
  const [showInitialQuestions, setShowInitialQuestions] = useState(false)
  const [activePreset, setActivePreset] = useState(0)

  // Ref for the chat area to allow programmatic scroll
  const chatAreaRef = useRef<HTMLDivElement>(null)

  const handleUpload = useCallback(
    (file: File) => {
      console.log("[page] handleUpload called:", {
        fileName: file.name,
        questions: initialQuestions,
      })
      setShowInitialQuestions(true)
      upload(file, initialQuestions)
    },
    [upload, initialQuestions],
  )

  const presets = initialQuestions

  const handleAsk = useCallback(
    (question: string) => {
      ask(question)
    },
    [ask],
  )

  return (
    <div className="mx-auto flex min-h-dvh w-full max-w-4xl flex-col px-4 py-6 sm:px-6">
      {/* ── Header ─────────────────────────────────────────────────── */}

       <header className="mb-6 flex items-center justify-between">
         <div>
           <h1 className="text-xl font-semibold tracking-tight text-gray-900 dark:text-zinc-100">
             VQA App
           </h1>
           <p className="text-sm text-gray-500 dark:text-zinc-400">
             Hỏi Đáp Trực Quan
           </p>
         </div>

         {/* Nút reset — chỉ hiển thị khi có ảnh được tải lên */}
         {state.imagePreview && (
           <button
             onClick={reset}
             className="rounded-lg border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-600 transition-colors hover:bg-gray-100 dark:border-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800"
           >
             Ảnh mới
           </button>
         )}
       </header>

      {/* ── Image Upload Area ──────────────────────────────────────── */}

      {!state.imagePreview && (
        <section className="mb-6">
          <ImageUploader
            onUpload={handleUpload}
            busy={state.uploadStatus === "uploading"}
          />
          {state.uploadError && (
            <p className="mt-2 text-center text-sm text-red-600 dark:text-red-400">
              {state.uploadError}
            </p>
          )}

          {/* Initial question presets — shown right after upload starts */}
          {showInitialQuestions && state.uploadStatus === "idle" && (
            <div className="mt-4 flex flex-wrap gap-2">
              {presets.map((q, i) => (
                <button
                  key={i}
                  onClick={() => setActivePreset(i)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                    activePreset === i
                      ? "bg-blue-600 text-white"
                      : "bg-gray-100 text-gray-600 hover:bg-gray-200 dark:bg-zinc-800 dark:text-zinc-400 dark:hover:bg-zinc-700"
                  }`}
                >
                  {q}
                </button>
              ))}
            </div>
          )}
        </section>
      )}

      {/* ── Preview + Chat ─────────────────────────────────────────── */}

      {state.imagePreview && (
        <div className="flex flex-1 flex-col gap-4 sm:flex-row">
          {/* Image preview */}
          <div className="flex shrink-0 items-start justify-center sm:w-[280px]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={state.imagePreview}
              alt="Uploaded"
              className="max-h-72 w-full rounded-xl object-contain ring-1 ring-gray-200 dark:ring-zinc-800 sm:max-h-96"
            />
          </div>

          {/* Chat panel */}
          <div className="flex flex-1 flex-col rounded-xl border border-gray-200 bg-white dark:border-zinc-800 dark:bg-zinc-900/60">
            {/* Messages */}
            <div ref={chatAreaRef} className="flex flex-1 flex-col overflow-hidden">
              <ChatContainer entries={state.chat} busy={state.isAsking} />
            </div>

            {/* Error banner */}
            {state.askError && (
              <p className="border-t border-red-200 px-3 py-1.5 text-xs text-red-600 dark:border-red-900/50 dark:text-red-400">
                {state.askError}
              </p>
            )}

            {/* Input */}
            <div className="border-t border-gray-200 p-3 dark:border-zinc-800">
              <QuestionInput
                onSubmit={handleAsk}
                disabled={state.isAsking}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
