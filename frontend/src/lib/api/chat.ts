import { ConversationItem, ChatMessage } from "@/src/types/chat";

const SERVER_URL =
  process.env.NEXT_PUBLIC_SERVER_URL ||
  process.env.SERVER_URL ||
  "http://localhost:8000";

/**
 * Fetches all chat conversations for the authenticated user (/api/agent/conversations).
 * @param token - Authorization token from session.backendAccessToken
 */
export async function getUserConversations(
  token?: string,
): Promise<ConversationItem[]> {
  if (!token) {
    console.warn(
      "getUserConversations: No authorization token provided in session.",
    );
  }

  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/agent/conversations`;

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
        "Content-Type": "application/json",
      },
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(
        `Failed to fetch conversations: ${response.status} ${response.statusText}`,
      );
    }

    const data: ConversationItem[] = await response.json();
    return Array.isArray(data) ? data : [];
  } catch (error) {
    console.error("Error fetching user conversations from backend:", error);
    return [];
  }
}

/**
 * Fetches all historical messages for a specific conversation (/api/agent/conversations/{conversation_id}/messages).
 * @param conversationId - The 24-character hex MongoDB ObjectId of the conversation
 * @param token - Authorization token from session.backendAccessToken
 */
export async function getConversationMessages(
  conversationId: string,
  token?: string,
): Promise<ChatMessage[]> {
  if (!conversationId) return [];

  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/agent/conversations/${conversationId}/messages`;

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
        "Content-Type": "application/json",
      },
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(
        `Failed to fetch conversation messages: ${response.status} ${response.statusText}`,
      );
    }

    const data: ChatMessage[] = await response.json();
    return Array.isArray(data) ? data : [];
  } catch (error) {
    console.error(`Error fetching messages for conversation ${conversationId}:`, error);
    return [];
  }
}
