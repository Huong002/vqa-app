/** Application constants. */

/** Base URL for the VQA backend API. */
export const API_BASE_URL: string =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"

/** Maximum upload file size in bytes (16 MB). */
export const MAX_UPLOAD_BYTES = 16 * 1024 * 1024

/** Accepted MIME types for image upload. */
export const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"]
