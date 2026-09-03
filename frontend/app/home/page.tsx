"use client";

import { useState, useRef, useEffect } from "react";
import Link from "next/link";
import {
  Sparkles,
  ArrowUp,
  Image as ImageIcon,
  Mic,
  Compass,
  Palette,
  Briefcase,
  Sun,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import ActionButton from "@/components/home/ActionButton";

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
  const [prompt, setPrompt] = useState("");

  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handlePromptSelect = (text: string) => {
    setPrompt(text);
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    // Prompt submission handler
    console.log("Submitting prompt:", prompt);
  };

  return (
    <div className="min-h-screen w-full bg-background text-foreground flex flex-col justify-between items-center relative px-4 py-6">
      {/* Top Header Bar (GPT-like without sidebar) */}
      <header className="w-full max-w-5xl flex items-center justify-between py-2">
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
      </header>

      {/* Main Centered Content */}
      <main className="w-full max-w-3xl flex-1 flex flex-col items-center justify-center gap-8 py-10">
        {/* Title & Greeting */}
        <div className="text-center space-y-3">
          <h1 className="text-3xl sm:text-4xl md:text-5xl font-heading font-bold tracking-tight bg-linear-to-r from-foreground via-foreground/90 to-foreground/70 bg-clip-text text-transparent">
            What can Wardly style for you today?
          </h1>
          <p className="text-muted-foreground text-sm sm:text-base max-w-lg mx-auto">
            Ask for outfit recommendations, color combinations, or capsule
            wardrobe advice tailored to your style.
          </p>
        </div>

        {/* Prominent Centered Input Box */}
        <form
          onSubmit={handleSubmit}
          className="w-full rounded-3xl border border-border/80 bg-card/70 backdrop-blur-md shadow-xl hover:border-primary/40 focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20 transition-all duration-200 p-4 flex flex-col gap-3"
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

          {/* Action Row inside Input Container */}
          <div className="flex items-center justify-between pt-2 border-t border-border/40">
            {/* Left Action Buttons */}
            <div className="flex items-center gap-1">
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="text-muted-foreground hover:text-foreground rounded-full"
                title="Attach item or photo"
              >
                <ImageIcon className="w-4 h-4" />
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="text-muted-foreground hover:text-foreground rounded-full"
                title="Voice input"
              >
                <Mic className="w-4 h-4" />
              </Button>
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              disabled={!prompt.trim()}
              size="icon"
              className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-30 transition-transform active:scale-95"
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
      </main>

      {/* Minimal Footer */}
      <footer className="w-full text-center py-2 text-xs text-muted-foreground">
        Wardly AI can help you curate your personal wardrobe and style.
      </footer>

      {/* Bottom-Right Floating Action Button (FAB) */}
      <ActionButton />
    </div>
  );
}
