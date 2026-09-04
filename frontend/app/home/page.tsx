"use client";

import { useState, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import {
  Sparkles,
  ArrowUp,
  Compass,
  Palette,
  Briefcase,
  Sun,
  History,
  Layers,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import ActionButton from "@/components/home/ActionButton";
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
} from "@/src/lib/slices/chatSlice";
import ChatMessageItem from "@/components/chat/ChatMessageItem";
import ChatThinkingIndicator from "@/components/chat/ChatThinkingIndicator";
import ChatInput from "@/components/chat/ChatInput";

const SUGGESTED_PROMPTS = [
  {
    icon: Briefcase,
    text: "Business casual outfit with dark navy blazer",
  },
  {
    icon: Sun,
    text: "Summer wedding guest dress ideas",
  },
  {
    icon: Compass,
    text: "5-day capsule packing list for Tokyo",
  },
  {
    icon: Palette,
    text: "What colors match best with olive green?",
  },
];

export default function HomePage() {
  const router = useRouter();
  const { data: session } = useSession();
  const token = session?.backendAccessToken;

  const dispatch = useAppDispatch();
  const { messages, isThinking } = useAppSelector((state) => state.chat);

  const [prompt, setPrompt] = useState("");
  const [isTransitioning, setIsTransitioning] = useState(false);

  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handlePromptSelect = (text: string) => {
    setPrompt(text);
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  };

  const handleStartChat = async (userPrompt: string) => {
    if (!userPrompt.trim()) return;

    // 1. Transition home page layout to chat mode
    setIsTransitioning(true);

    const tempUserMsg = {
      id: `temp-${Date.now()}`,
      conversation_id: "new",
      owner_id: "user",
      role: "user" as const,
      content: userPrompt,
      created_at: new Date().toISOString(),
    };

    // 2. Update Redux store
    dispatch(setMessages([tempUserMsg]));
    dispatch(setThinking(true));
    dispatch(setError(null));

    try {
      // 3. Call backend endpoint to create new conversation
      const res = await sendAgentMessage(userPrompt, null, token);

      if (res?.conversation_id) {
        dispatch(setCurrentConversationId(res.conversation_id));

        if (res.messages) {
          dispatch(setMessages(res.messages));
        }

        const title =
          res.messages && res.messages.length > 0
            ? res.messages[0].content
            : userPrompt;

        dispatch(setCurrentTitle(title));

        dispatch(
          addOrUpdateConversation({
            _id: res.conversation_id,
            owner_id: session?.user?.email || "user",
            title,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          })
        );

        // 4. Update route URL seamlessly to /chat/<conversation_id>
        router.replace(`/chat/${res.conversation_id}`);
      }
    } catch (err: unknown) {
      console.error("Error starting chat:", err);
      const errorMsg =
        err instanceof Error
          ? err.message
          : "Failed to connect to Wardly AI. Please try again.";
      dispatch(setError(errorMsg));
    } finally {
      dispatch(setThinking(false));
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    handleStartChat(prompt.trim());
  };

  return (
    <div className="min-h-screen w-full bg-background text-foreground flex flex-col justify-between items-center relative px-4 py-6">
      {/* Header Bar */}
      <header className="w-full max-w-5xl flex items-center justify-between py-2 z-20">
        <div className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-xl bg-primary/10 border border-primary/20 flex items-center justify-center text-primary">
            <Sparkles className="w-5 h-5" />
          </div>
          <span className="font-heading font-bold text-xl tracking-tight">
            Wardly
          </span>
          <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full font-medium ml-1">
            AI Stylist
          </span>
        </div>

        <div className="flex items-center gap-2">
          <Link href="/chat/history">
            <Button variant="outline" size="sm" className="gap-1.5 rounded-full text-xs">
              <History className="w-3.5 h-3.5" />
              <span>History</span>
            </Button>
          </Link>
          <Link href="/wardrobe">
            <Button variant="outline" size="sm" className="gap-1.5 rounded-full text-xs">
              <Layers className="w-3.5 h-3.5" />
              <span>Wardrobe</span>
            </Button>
          </Link>
        </div>
      </header>

      {/* Main Content Area: Switches between Centered Prompt and Interactive Chat Feed */}
      <main className="w-full max-w-3xl flex-1 flex flex-col items-center justify-center py-6 z-10 transition-all duration-500">
        {!isTransitioning ? (
          /* Landing Centered Input View */
          <div className="w-full flex flex-col items-center gap-8 my-auto animate-in fade-in zoom-in-95 duration-300">
            {/* Title & Greeting */}
            <div className="text-center space-y-3">
              <h1 className="text-3xl sm:text-4xl md:text-5xl font-heading font-bold tracking-tight bg-gradient-to-r from-foreground via-foreground/90 to-foreground/70 bg-clip-text text-transparent">
                What can Wardly style for you today?
              </h1>
              <p className="text-muted-foreground text-sm sm:text-base max-w-lg mx-auto">
                Ask for outfit recommendations, color combinations, or capsule
                wardrobe advice tailored to your style.
              </p>
            </div>

            {/* Prominent Centered Input Container */}
            <form
              onSubmit={handleSubmit}
              className="w-full rounded-3xl border border-border/80 bg-card/70 backdrop-blur-md shadow-xl hover:border-primary/40 focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20 transition-all duration-300 p-4 flex flex-col gap-3"
            >
              <textarea
                ref={textareaRef}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit(e);
                  }
                }}
                placeholder="Ask Wardly about outfit ideas, dress codes, or what to wear..."
                rows={3}
                className="w-full bg-transparent border-0 outline-none resize-none text-foreground placeholder:text-muted-foreground text-base sm:text-lg focus:ring-0 focus:outline-none"
              />

              <div className="flex items-center justify-between pt-2 border-t border-border/40">
                <div className="flex items-center gap-1"></div>

                <Button
                  type="submit"
                  disabled={!prompt.trim()}
                  size="icon"
                  className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-30 transition-transform active:scale-95 cursor-pointer"
                >
                  <ArrowUp className="w-5 h-5" />
                </Button>
              </div>
            </form>

            {/* Suggested Query Chips */}
            <div className="w-full space-y-3">
              <p className="text-xs font-medium text-muted-foreground text-center uppercase tracking-wider">
                Suggested Queries
              </p>
              <div className="flex flex-wrap items-center justify-center gap-2">
                {SUGGESTED_PROMPTS.map((item, index) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={index}
                      type="button"
                      onClick={() => handlePromptSelect(item.text)}
                      className="flex items-center gap-2 px-3.5 py-2 rounded-full border border-border/60 bg-muted/30 hover:bg-accent hover:border-primary/40 text-xs sm:text-sm text-foreground transition-all duration-150 cursor-pointer shadow-xs"
                    >
                      <Icon className="w-3.5 h-3.5 text-primary shrink-0" />
                      <span>{item.text}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        ) : (
          /* Transitioned Active Chat View with Bottom Input Box & Thinking Indicator */
          <div className="w-full flex-1 flex flex-col justify-between py-4 pb-28 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="flex-1 space-y-4">
              {messages.map((msg) => (
                <ChatMessageItem key={msg.id || msg.created_at} message={msg} />
              ))}

              {isThinking && <ChatThinkingIndicator />}
            </div>

            {/* Bottom-Fixed Input Container during thinking / message wait */}
            <div className="fixed bottom-0 left-0 right-0 z-30 p-4 bg-gradient-to-t from-background via-background/95 to-transparent pt-6">
              <div className="max-w-3xl mx-auto">
                <ChatInput
                  onSendMessage={(newText) => handleStartChat(newText)}
                  disabled={isThinking}
                />
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      {!isTransitioning && (
        <footer className="w-full text-center py-2 text-xs text-muted-foreground z-10">
          Wardly AI can help you curate your personal wardrobe and style.
        </footer>
      )}

      {/* Bottom-Right Floating Action Button (FAB) */}
      <ActionButton />
    </div>
  );
}
