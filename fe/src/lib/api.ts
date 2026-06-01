/** API service layer wrapping all VQA backend calls. */

import axios from "axios"

import { API_BASE_URL } from "./constants"
import type {
  AskResponse,
  ChatHistoryResponse,
  ImageAnalyzeResponse,
} from "./types"

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30_000,
})

/** Upload an image and optionally submit initial questions. */
export async function uploadImage(
  file: File,
  questions?: string[],
  onProgress?: (pct: number) => void,
): Promise<ImageAnalyzeResponse> {
  const form = new FormData()
  form.append("file", file)
  if (questions && questions.length > 0) {
    // FastAPI supports multiple values for the same query param
    for (const q of questions) {
      form.append("questions", q)
    }
  }

  const { data } = await client.post<ImageAnalyzeResponse>("/images/analyze", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress(progressEvent) {
      if (progressEvent.total && onProgress) {
        onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total))
      }
    },
  })
  return data
}

/** Ask a follow-up question about a previously uploaded image. */
export async function askQuestion(
  imageId: string,
  question: string,
): Promise<AskResponse> {
  const { data } = await client.post<AskResponse>(`/images/${imageId}/ask`, {
    question,
  })
  return data
}

/** Fetch the full chat history for an image. */
export async function getChatHistory(
  imageId: string,
): Promise<ChatHistoryResponse> {
  const { data } = await client.get<ChatHistoryResponse>(`/images/${imageId}/chat`)
  return data
}

/** Health check. */
export async function healthCheck(): Promise<boolean> {
  try {
    const { data } = await client.get("/health")
    return data?.status === "ok"
  } catch {
    return false
  }
}
