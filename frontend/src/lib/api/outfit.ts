import { AgentResponse } from "@/src/types/agent-response";
import axios, { AxiosError } from "axios";

const SERVER_URL = process.env.SERVER_URL || "http://localhost:8000";

/**
 * Fetches all wardrobe items for the authenticated user.
 * @param token - Authorization token from session.backendAccessToken
 */
export async function getAgentResponse(
  token: string,
  message: string,
): Promise<AgentResponse> {
  if (!token) {
    console.warn(
      "getWardrobeItems: No authorization token provided in session.",
    );
  }

  const cleanServerUrl = SERVER_URL.trim().replace(/\/$/, "");
  const url = `${cleanServerUrl}/api/agent/chat`;

  try {
    const authHeader = token
      ? token.startsWith("Bearer ")
        ? token
        : `Bearer ${token}`
      : "";

    const response = await axios.post(
      url,
      {
        message,
      },
      {
        headers: {
          Authorization: authHeader,
        },
      },
    );

    const data: AgentResponse = response.data;
    return data;
  } catch (error) {
    if (error instanceof AxiosError) {
      throw new Error(
        `Failed to fetch wardrobe items:${error.message} ${error.cause}`,
      );
    }
    throw error;
  }
}
