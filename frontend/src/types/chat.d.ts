export interface ConversationItem {
  _id: string;
  owner_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessageToolCall {
  id?: string;
  name?: string;
  arguments?: Record<string, unknown>;
  message?: string | null;
  result?: {
    tool?: string;
    data?: unknown;
  };
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  owner_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  tool_calls?: ChatMessageToolCall[];
  created_at: string;
}
