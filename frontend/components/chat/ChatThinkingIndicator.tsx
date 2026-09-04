"use client";

import { Sparkles, Bot } from "lucide-react";

export default function ChatThinkingIndicator() {
  return (
    <div className="flex gap-3 sm:gap-4 my-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
      {/* Bot Avatar */}
      <div className="w-9 h-9 rounded-xl bg-card border border-primary/20 text-primary flex items-center justify-center shrink-0 shadow-xs">
        <Bot className="w-5 h-5 animate-pulse text-primary" />
      </div>

      {/* Thinking Bubble */}
      <div className="flex flex-col items-start max-w-[80%]">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-muted-foreground mb-1.5 px-1">
          <Sparkles className="w-3.5 h-3.5 text-primary animate-spin" />
          <span>Wardly AI</span>
        </div>

        <div className="p-4 rounded-2xl rounded-tl-xs bg-card border border-border/80 text-card-foreground shadow-xs flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-primary animate-bounce [animation-delay:-0.3s]"></span>
            <span className="w-2 h-2 rounded-full bg-primary animate-bounce [animation-delay:-0.15s]"></span>
            <span className="w-2 h-2 rounded-full bg-primary animate-bounce"></span>
          </div>
          <span className="text-xs text-muted-foreground font-medium">
            Wardly AI is scanning your closet & styling recommendations...
          </span>
        </div>
      </div>
    </div>
  );
}
