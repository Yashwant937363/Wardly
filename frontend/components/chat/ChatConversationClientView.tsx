"use client";

import { useEffect, useRef, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { Sparkles, ArrowLeft, History, Layers, Plus } from "lucide-react";
import { ChatMessage, ConversationItem } from "@/src/types/chat";
import { sendAgentMessage } from "@/src/lib/api/chat";
import { useAppDispatch, useAppSelector } from "@/src/lib/hooks";
import {
  setMessages,
  addMessage,
  setThinking,
  setCurrentConversationId,
  setCurrentTitle,
  addOrUpdateConversation,
  setError,
  addResponseMessages,
} from "@/src/lib/slices/chatSlice";
import { Button } from "@/components/ui/button";
import ChatMessageItem from "./ChatMessageItem";
import ChatThinkingIndicator from "./ChatThinkingIndicator";
import ChatInput from "./ChatInput";
import ActionButton from "@/components/home/ActionButton";

interface ChatConversationClientViewProps {
  conversationId: string;
  initialMessages: ChatMessage[];
  initialConversation?: ConversationItem | null;
}

export default function ChatConversationClientView({
  conversationId,
  initialMessages,
  initialConversation,
}: ChatConversationClientViewProps) {
  const router = useRouter();
  const { data: session } = useSession();
  const token = session?.backendAccessToken;

  const dispatch = useAppDispatch();
  const { messages, isThinking, currentTitle } = useAppSelector(
    (state) => state.chat,
  );

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  // Initialize Redux state on mount or conversation change
  useEffect(() => {
    dispatch(setCurrentConversationId(conversationId));
    dispatch(setMessages(initialMessages));

    const title =
      initialConversation?.title ||
      (initialMessages.length > 0
        ? initialMessages[0].content
        : "Chat Session");
    dispatch(setCurrentTitle(title));

    if (initialConversation) {
      dispatch(addOrUpdateConversation(initialConversation));
    }
  }, [conversationId, initialMessages, initialConversation, dispatch]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isThinking, scrollToBottom]);

  const handleSendMessage = async (content: string) => {
    if (!content.trim()) return;

    // 1. Optimistic User Message
    const userMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      conversation_id: conversationId,
      owner_id: "user",
      role: "user",
      content,
      created_at: new Date().toISOString(),
    };

    dispatch(addMessage(userMsg));
    dispatch(setThinking(true));
    dispatch(setError(null));

    try {
      // 2. Call backend chat API
      const res = await sendAgentMessage(content, conversationId, token);

      if (res?.messages) {
        dispatch(addResponseMessages(res.messages));
      }

      const activeConvId = res?.conversation_id || conversationId;
      dispatch(setCurrentConversationId(activeConvId));

      const updatedTitle =
        res.messages && res.messages.length > 0
          ? res.messages[0].content
          : "AI Styling Session";

      dispatch(setCurrentTitle(updatedTitle));
      dispatch(
        addOrUpdateConversation({
          _id: activeConvId,
          owner_id: session?.user?.email || "user",
          title: updatedTitle,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }),
      );
    } catch (err: unknown) {
      console.error("Chat error:", err);
      const errMsg =
        err instanceof Error
          ? err.message
          : "Failed to process chat message. Please try again.";
      dispatch(setError(errMsg));
    } finally {
      dispatch(setThinking(false));
    }
  };

  const displayTitle = currentTitle || "Wardly AI Stylist";

  return (
    <div className="min-h-screen w-full bg-background text-foreground flex flex-col justify-between items-center relative">
      {/* Top Header Bar */}
      <header className="sticky top-0 z-30 w-full max-w-5xl bg-background/80 backdrop-blur-md border-b border-border/60 px-4 py-3 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <Link href="/chat/history" aria-label="Back to Chat History">
            <Button
              variant="ghost"
              size="icon"
              className="rounded-full shrink-0"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
          </Link>
          <div className="min-w-0 flex flex-col">
            <h1 className="text-base sm:text-lg font-bold font-heading truncate flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-primary shrink-0" />
              <span className="truncate">{displayTitle}</span>
            </h1>
            <span className="text-[11px] text-muted-foreground font-mono truncate">
              Session ID: {conversationId.substring(0, 12)}...
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Link href="/chat/history">
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 rounded-full text-xs"
            >
              <History className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">History</span>
            </Button>
          </Link>
          <Link href="/wardrobe">
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5 rounded-full text-xs"
            >
              <Layers className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Wardrobe</span>
            </Button>
          </Link>
          <Button
            variant="default"
            size="sm"
            onClick={() => router.push("/home")}
            className="gap-1.5 rounded-full text-xs cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>New Chat</span>
          </Button>
        </div>
      </header>

      {/* Main Messages Scroll Container */}
      <main className="w-full max-w-3xl flex-1 flex flex-col py-6 overflow-y-auto pb-32">
        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center py-16 text-muted-foreground gap-3">
            <div className="p-4 rounded-2xl bg-primary/10 text-primary">
              <Sparkles className="w-8 h-8" />
            </div>
            <h2 className="text-lg font-semibold font-heading text-foreground">
              Start styling with Wardly AI
            </h2>
            <p className="text-sm max-w-sm">
              Ask for outfit suggestions, fashion advice, or wardrobe matching
              ideas.
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <ChatMessageItem key={msg.id || msg.created_at} message={msg} />
          ))
        )}

        {/* AI Thinking Animation */}
        {isThinking && <ChatThinkingIndicator />}

        <div ref={messagesEndRef} />
      </main>

      {/* Fixed Bottom Input Area */}
      <div className="fixed bottom-0 left-0 right-0 z-30 p-4 bg-linear-to-t from-background via-background/95 to-transparent pt-6">
        <div className="max-w-3xl mx-auto">
          <ChatInput onSendMessage={handleSendMessage} disabled={isThinking} />
        </div>
      </div>

      {/* FAB Option button */}
      <ActionButton />
    </div>
  );
}
