import { createSlice, PayloadAction } from "@reduxjs/toolkit";
import { ConversationItem, ChatMessage } from "@/src/types/chat";

export interface ChatState {
  conversations: ConversationItem[];
  currentConversationId: string | null;
  currentTitle: string | null;
  messages: ChatMessage[];
  isThinking: boolean;
  isSending: boolean;
  error: string | null;
}

const initialState: ChatState = {
  conversations: [],
  currentConversationId: null,
  currentTitle: null,
  messages: [],
  isThinking: false,
  isSending: false,
  error: null,
};

export const chatSlice = createSlice({
  name: "chat",
  initialState,
  reducers: {
    setConversations: (state, action: PayloadAction<ConversationItem[]>) => {
      state.conversations = action.payload;
    },
    addOrUpdateConversation: (
      state,
      action: PayloadAction<ConversationItem>,
    ) => {
      const index = state.conversations.findIndex(
        (c) => c._id === action.payload._id,
      );
      if (index >= 0) {
        state.conversations[index] = action.payload;
      } else {
        state.conversations.unshift(action.payload);
      }
    },
    setCurrentConversationId: (state, action: PayloadAction<string | null>) => {
      state.currentConversationId = action.payload;
    },
    setCurrentTitle: (state, action: PayloadAction<string | null>) => {
      state.currentTitle = action.payload;
    },
    setMessages: (state, action: PayloadAction<ChatMessage[]>) => {
      state.messages = action.payload;
    },
    addResponseMessages: (state, action: PayloadAction<ChatMessage[]>) => {
      state.messages.pop(); // Remove the last message (user message) before adding the response messages
      state.messages.push(...action.payload);
    },
    addMessage: (state, action: PayloadAction<ChatMessage>) => {
      state.messages.push(action.payload);
    },
    setThinking: (state, action: PayloadAction<boolean>) => {
      state.isThinking = action.payload;
    },
    setSending: (state, action: PayloadAction<boolean>) => {
      state.isSending = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
    resetChat: (state) => {
      state.currentConversationId = null;
      state.currentTitle = null;
      state.messages = [];
      state.isThinking = false;
      state.isSending = false;
      state.error = null;
    },
  },
});

export const {
  setConversations,
  addOrUpdateConversation,
  setCurrentConversationId,
  setCurrentTitle,
  setMessages,
  addMessage,
  addResponseMessages,
  setThinking,
  setSending,
  setError,
  resetChat,
} = chatSlice.actions;

export default chatSlice.reducer;
