import {
  WardrobeItemResponse,
  PendingJobItem,
  UploadWardrobeResponse,
  FetchPendingItemsResponse,
  SubmitUserInputPayload,
  SubmitUserInputResponse,
} from "@/src/types/wardrobe-item";

const SERVER_URL =
  process.env.NEXT_PUBLIC_SERVER_URL ||
  process.env.SERVER_URL ||
  "http://localhost:8000";

export interface FetchWardrobeItemsResponse {
  message: string;
  data: WardrobeItemResponse[];
}

/**
 * Fetches all wardrobe items for the authenticated user.
 * @param token - Authorization token from session.backendAccessToken
 */
export async function getWardrobeItems(
  token?: string,
): Promise<WardrobeItemResponse[]> {
  if (!token) {
    console.warn(
      "getWardrobeItems: No authorization token provided in session.",
    );
  }

  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/item/all`;

  try {
    const authHeader = token
      ? token.startsWith("Bearer ")
        ? token
        : `Bearer ${token}`
      : "";

    const response = await fetch(url, {
      method: "GET",
      headers: {
        Authorization: authHeader,
      },
    });

    if (!response.ok) {
      throw new Error(
        `Failed to fetch wardrobe items: ${response.status} ${response.statusText}`,
      );
    }

    const data: FetchWardrobeItemsResponse = await response.json();

    return data?.data || [];
  } catch (error) {
    console.error("Error fetching wardrobe items from backend:", error);
    return [];
  }
}

/**
 * Uploads up to 10 wardrobe item images concurrently to backend bulk upload queue (/api/item/upload).
 * @param files - Array of image Files
 * @param token - Authorization token
 */
export async function uploadWardrobeItems(
  files: File[],
  token?: string,
): Promise<UploadWardrobeResponse> {
  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/item/upload`;

  const formData = new FormData();
  files.forEach((file) => {
    formData.append("images", file);
  });

  const authHeader = token
    ? token.startsWith("Bearer ")
      ? token
      : `Bearer ${token}`
    : "";

  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: authHeader,
    },
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail ||
        errorData.message ||
        `Upload failed with status ${response.status}`,
    );
  }

  const data: UploadWardrobeResponse = await response.json();
  return data;
}

/**
 * Fetches all pending / processing upload jobs for the authenticated user (/api/item/pending).
 * @param token - Authorization token
 */
export async function getPendingWardrobeItems(
  token?: string,
): Promise<PendingJobItem[]> {
  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/item/pending`;

  try {
    const authHeader = token
      ? token.startsWith("Bearer ")
        ? token
        : `Bearer ${token}`
      : "";

    const response = await fetch(url, {
      method: "GET",
      headers: {
        Authorization: authHeader,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(
        `Failed to fetch pending wardrobe items: ${response.status} ${response.statusText}`,
      );
    }

    const data: FetchPendingItemsResponse = await response.json();
    return data?.data || [];
  } catch (error) {
    console.error("Error fetching pending wardrobe items:", error);
    return [];
  }
}

/**
 * Submits user responses to clarifying questions for a pending upload job (/api/item/user-input).
 * @param payload - Object containing job_id and answers dictionary
 * @param token - Authorization token
 */
export async function submitJobUserInput(
  payload: SubmitUserInputPayload,
  token?: string,
): Promise<SubmitUserInputResponse> {
  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/item/user-input`;

  const authHeader = token
    ? token.startsWith("Bearer ")
      ? token
      : `Bearer ${token}`
    : "";

  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: authHeader,
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail ||
        errorData.message ||
        `Submitting user input failed with status ${response.status}`,
    );
  }

  const data: SubmitUserInputResponse = await response.json();
  return data;
}

export const fetchWardrobeItems = getWardrobeItems;
export const getAllWardrobeItems = getWardrobeItems;
