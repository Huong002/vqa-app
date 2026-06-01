/** Shared type definitions for the VQA frontend. */

/** A single answer returned by the API. */
export interface AnswerResponse {
  question: string
  answer: string
  confidence: number | null
}

/** Full response after uploading + analyzing an image. */
export interface ImageAnalyzeResponse {
  image_id: string
  filename: string
  width: number
  height: number
  answers: AnswerResponse[]
}

/** Response from POST /images/{id}/ask. */
export interface AskResponse {
  question: string
  answer: string
  confidence: number | null
}

/** One turn in the conversation history. */
export interface ChatEntry {
  question: string
  answer: string
  confidence: number | null
  timestamp: string
}

/** Chat history response from GET /images/{id}/chat. */
export interface ChatHistoryResponse {
  image_id: string
  chat: ChatEntry[]
}

/** Error body from the API. */
export interface ApiError {
  detail: string
  code?: string
}

// ── UI state types ─────────────────────────────────────────────────────────

export type UploadStatus = "idle" | "uploading" | "success" | "error"

export interface VQAState {
  /** Current uploaded image preview (data URL). */
  imagePreview: string | null
  /** Image ID returned from the backend. */
  imageId: string | null
  /** Upload status. */
  uploadStatus: UploadStatus
  /** Upload error message. */
  uploadError: string | null
  /** Chat history for the current image. */
  chat: ChatEntry[]
  /** Whether a question is being answered. */
  isAsking: boolean
  /** Ask error message. */
  askError: string | null
}
