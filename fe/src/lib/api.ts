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
  timeout: 300_000, // pipeline chạy model CPU có thể mất 60-90s hoặc lâu hơn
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

  console.groupCollapsed("[api] uploadImage — POST /images/analyze")
  console.log("File:", file.name)
  console.log("Questions:", questions)
  console.log("Target URL:", `${API_BASE_URL}/images/analyze`)
  for (const [k, v] of form.entries()) {
    if (v instanceof File) {
      console.log(`  form[${k}]: File(name=${v.name}, size=${(v.size / 1024).toFixed(1)} KB, type=${v.type})`)
    } else {
      console.log(`  form[${k}]: ${v}`)
    }
  }
  console.groupEnd()

  const t0 = performance.now()

  try {
    const { data } = await client.post<ImageAnalyzeResponse>("/images/analyze", form, {
      // Let axios set Content-Type with the boundary — explicit header breaks multipart parsing.
      onUploadProgress(progressEvent) {
        if (progressEvent.total && onProgress) {
          const pct = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          console.log(`[api] upload progress: ${pct}% (${(progressEvent.loaded / 1024).toFixed(0)} KB / ${(progressEvent.total / 1024).toFixed(0)} KB)`)
          onProgress(pct)
        }
      },
    })

    const elapsed = (performance.now() - t0).toFixed(0)
    console.log(`[api] ✅ Upload success (${elapsed}ms):`, data)
    return data
  } catch (err) {
    const elapsed = (performance.now() - t0).toFixed(0)
    console.error(`[api] ❌ Upload failed (${elapsed}ms):`, err)
    if (axios.isAxiosError(err)) {
      console.error("  Axios error details:", {
        status: err.response?.status,
        statusText: err.response?.statusText,
        responseBody: err.response?.data,
        config: {
          url: err.config?.url,
          method: err.config?.method,
          baseURL: err.config?.baseURL,
        },
      })
    }
    throw err
  }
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
