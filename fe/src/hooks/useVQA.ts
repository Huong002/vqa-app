"use client"

/**
 * Custom hook that encapsulates all VQA state management.
 *
 * Handles image upload (with progress), question asking, and error recovery.
 */

import { useCallback, useReducer } from "react"

import * as api from "@/src/lib/api"
import type { ChatEntry, VQAState } from "@/src/lib/types"
import { ACCEPTED_IMAGE_TYPES, MAX_UPLOAD_BYTES } from "@/src/lib/constants"

// ── State ──────────────────────────────────────────────────────────────────

const initialState: VQAState = {
  imagePreview: null,
  imageId: null,
  uploadStatus: "idle",
  uploadError: null,
  chat: [],
  isAsking: false,
  askError: null,
}

type Action =
  | { type: "UPLOAD_START" }
  | { type: "UPLOAD_SUCCESS"; imageId: string; preview: string; initialChat: ChatEntry[] }
  | { type: "UPLOAD_ERROR"; error: string }
  | { type: "ASK_START" }
  | { type: "ASK_SUCCESS"; entry: ChatEntry }
  | { type: "ASK_ERROR"; error: string }
  | { type: "RESET" }

function reducer(state: VQAState, action: Action): VQAState {
  switch (action.type) {
    case "UPLOAD_START":
      return { ...state, uploadStatus: "uploading", uploadError: null }
    case "UPLOAD_SUCCESS":
      return {
        ...state,
        uploadStatus: "success",
        imageId: action.imageId,
        imagePreview: action.preview,
        chat: action.initialChat,
        uploadError: null,
      }
    case "UPLOAD_ERROR":
      return { ...state, uploadStatus: "error", uploadError: action.error }
    case "ASK_START":
      return { ...state, isAsking: true, askError: null }
    case "ASK_SUCCESS":
      return {
        ...state,
        isAsking: false,
        chat: [...state.chat, action.entry],
      }
    case "ASK_ERROR":
      return { ...state, isAsking: false, askError: action.error }
    case "RESET":
      return initialState
    default:
      return state
  }
}

// ── Hook ───────────────────────────────────────────────────────────────────

export function useVQA() {
  const [state, dispatch] = useReducer(reducer, initialState)

  /** Upload an image file and (optionally) ask initial questions. */
  const upload = useCallback(
    async (file: File, questions?: string[]) => {
      // Client-side validation
      if (!ACCEPTED_IMAGE_TYPES.includes(file.type)) {
        console.warn("[useVQA] Rejected file type:", file.type)
        dispatch({
          type: "UPLOAD_ERROR",
          error: `Unsupported file type "${file.type}". Use JPEG, PNG, or WebP.`,
        })
        return
      }
      if (file.size > MAX_UPLOAD_BYTES) {
        console.warn("[useVQA] Rejected file size:", (file.size / 1024 / 1024).toFixed(1), "MB")
        dispatch({
          type: "UPLOAD_ERROR",
          error: `File is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Max 16 MB.`,
        })
        return
      }

      console.log("[useVQA] Validation passed, dispatching UPLOAD_START")
      dispatch({ type: "UPLOAD_START" })

      try {
        const preview = URL.createObjectURL(file)
        console.log("[useVQA] Calling api.uploadImage...")
        const t0 = performance.now()
        const res = await api.uploadImage(file, questions)
        const elapsed = (performance.now() - t0).toFixed(0)
        console.log(`[useVQA] api.uploadImage returned (${elapsed}ms):`, res)

        const initialChat: ChatEntry[] = res.answers.map((a) => ({
          question: a.question,
          answer: a.answer,
          confidence: a.confidence,
          timestamp: new Date().toISOString(),
        }))
        console.log("[useVQA] Mapped chat entries:", initialChat)

        dispatch({
          type: "UPLOAD_SUCCESS",
          imageId: res.image_id,
          preview,
          initialChat,
        })
        console.log("[useVQA] Dispatched UPLOAD_SUCCESS, image_id:", res.image_id)
      } catch (err: unknown) {
        const msg =
          err instanceof Error ? err.message : "Image upload failed unexpectedly."
        console.error("[useVQA] Caught upload error:", err)
        console.error("[useVQA] Error message for dispatch:", msg)
        dispatch({ type: "UPLOAD_ERROR", error: msg })
      }
    },
    [],
  )

  /** Ask a follow-up question about the current image. */
  const ask = useCallback(
    async (question: string) => {
      if (!state.imageId) return

      dispatch({ type: "ASK_START" })

      try {
        const res = await api.askQuestion(state.imageId, question)
        dispatch({
          type: "ASK_SUCCESS",
          entry: {
            question: res.question,
            answer: res.answer,
            confidence: res.confidence,
            timestamp: new Date().toISOString(),
          },
        })
      } catch (err: unknown) {
        const msg =
          err instanceof Error ? err.message : "Failed to get an answer."
        dispatch({ type: "ASK_ERROR", error: msg })
      }
    },
    [state.imageId],
  )

  /** Reset everything (start over). */
  const reset = useCallback(() => {
    // Revoke the old object URL to avoid memory leaks
    if (state.imagePreview) {
      URL.revokeObjectURL(state.imagePreview)
    }
    dispatch({ type: "RESET" })
  }, [state.imagePreview])

  return { state, upload, ask, reset } as const
}
