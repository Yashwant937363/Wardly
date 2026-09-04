"use client";

import { useState, useRef } from "react";
import { ArrowUp, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  disabled?: boolean;
  placeholder?: string;
}

export default function ChatInput({
  onSendMessage,
  disabled = false,
  placeholder = "Ask Wardly about outfit ideas, dress codes, or what to wear...",
}: ChatInputProps) {
  const [prompt, setPrompt] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || disabled) return;
    onSendMessage(prompt.trim());
    setPrompt("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleTextareaInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setPrompt(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        160,
      )}px`;
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="w-full rounded-2xl border border-border/80 bg-card/90 backdrop-blur-md shadow-xl focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20 transition-all duration-200 p-3 flex flex-col gap-2"
    >
      <textarea
        ref={textareaRef}
        value={prompt}
        onChange={handleTextareaInput}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        rows={1}
        disabled={disabled}
        className="w-full bg-transparent border-0 outline-none resize-none text-foreground placeholder:text-muted-foreground text-sm sm:text-base focus:ring-0 focus:outline-none max-h-40 min-h-10 px-1 py-1"
      />

      <div className="flex items-center justify-between pt-1 border-t border-border/40">
        <span className="text-[11px] text-muted-foreground hidden sm:inline px-1">
          Press{" "}
          <kbd className="font-mono bg-muted px-1.5 py-0.5 rounded border text-[10px]">
            Enter ↵
          </kbd>{" "}
          to send,{" "}
          <kbd className="font-mono bg-muted px-1.5 py-0.5 rounded border text-[10px]">
            Shift+Enter
          </kbd>{" "}
          for newline
        </span>

        <div className="ml-auto flex items-center gap-2">
          <Button
            type="submit"
            disabled={!prompt.trim() || disabled}
            size="icon"
            className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-30 transition-transform active:scale-95 cursor-pointer w-8 h-8 sm:w-9 sm:h-9"
          >
            {disabled ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <ArrowUp className="w-4 h-4 sm:w-5 sm:h-5" />
            )}
          </Button>
        </div>
      </div>
    </form>
  );
}
