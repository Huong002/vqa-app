"use client"

import {
  type DragEvent,
  type ChangeEvent,
  useCallback,
  useRef,
  useState,
} from "react"

import { ACCEPTED_IMAGE_TYPES, MAX_UPLOAD_BYTES } from "@/src/lib/constants"

interface Props {
  /** Called with the file the user selected. */
  onUpload: (file: File) => void
  /** Whether an upload is in progress. */
  busy: boolean
}

export function ImageUploader({ onUpload, busy }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)

  const validate = useCallback((file: File): boolean => {
    if (!ACCEPTED_IMAGE_TYPES.includes(file.type)) {
      setValidationError(
        `Unsupported type "${file.type}". Use JPEG, PNG, or WebP.`,
      )
      return false
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setValidationError(
        `File too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Max 16 MB.`,
      )
      return false
    }
    setValidationError(null)
    return true
  }, [])

  const handleFile = useCallback(
    (file: File) => {
      console.log("[ImageUploader] File received:", {
        name: file.name,
        size: (file.size / 1024).toFixed(1) + " KB",
        type: file.type,
        lastModified: new Date(file.lastModified).toISOString(),
      })
      if (validate(file)) {
        console.log("[ImageUploader] Validation passed, calling onUpload()")
        onUpload(file)
      }
    },
    [onUpload, validate],
  )

  const onDrop = useCallback(
    (e: DragEvent<HTMLDivElement>) => {
      e.preventDefault()
      setDragging(false)
      const f = e.dataTransfer.files[0]
      if (f) handleFile(f)
    },
    [handleFile],
  )

  const onDragOver = useCallback((e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragging(true)
  }, [])

  const onDragLeave = useCallback(() => setDragging(false), [])

  const onInputChange = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      const f = e.target.files?.[0]
      if (f) handleFile(f)
    },
    [handleFile],
  )

  const idle = !busy && !validationError

  return (
    <div
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") inputRef.current?.click()
      }}
      onClick={() => inputRef.current?.click()}
      onDrop={onDrop}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      className={[
        "relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-10 text-center transition-all duration-200",
        busy && "pointer-events-none opacity-50",
        dragging
          ? "border-blue-500 bg-blue-50/60 dark:bg-blue-950/30"
          : "border-gray-300 bg-gray-50/50 hover:border-gray-400 hover:bg-gray-100/60 dark:border-zinc-700 dark:bg-zinc-900/40 dark:hover:border-zinc-500 dark:hover:bg-zinc-800/40",
      ].join(" ")}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_IMAGE_TYPES.join(",")}
        className="hidden"
        onChange={onInputChange}
      />

       {busy ? (
         <div className="flex flex-col items-center gap-3">
           <span className="h-8 w-8 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
           <p className="text-sm text-gray-500 dark:text-zinc-400">
             Đang phân tích ảnh…
           </p>
         </div>
       ) : validationError ? (
         <p className="max-w-xs text-sm text-red-600 dark:text-red-400">
           {validationError}
         </p>
       ) : (
         <>
           {/* Upload icon */}
           <svg
             className="mb-3 h-10 w-10 text-gray-400 dark:text-zinc-500"
             fill="none"
             viewBox="0 0 24 24"
             stroke="currentColor"
             strokeWidth={1.5}
           >
             <path
               strokeLinecap="round"
               strokeLinejoin="round"
               d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5"
             />
           </svg>
           <p className="text-sm font-medium text-gray-700 dark:text-zinc-300">
             Thả ảnh vào đây, hoặc nhấp để duyệt
           </p>
           <p className="mt-1 text-xs text-gray-400 dark:text-zinc-500">
             JPEG, PNG, WebP &middot; tối đa 16 MB
           </p>
         </>
       )}
    </div>
  )
}
