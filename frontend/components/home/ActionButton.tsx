"use client";

import { History, Shirt, Layers, Settings, X, Plus } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

const FAB_OPTIONS = [
  {
    title: "Recent Chat History",
    description: "Past styling conversations",
    href: "/chat/history",
    icon: History,
  },
  {
    title: "Generated Outfits",
    description: "AI-curated outfit collections",
    href: "/outfits",
    icon: Shirt,
  },
  {
    title: "Wardrobe",
    description: "Manage your clothes & digital closet",
    href: "/wardrobe",
    icon: Layers,
  },
  {
    title: "Settings",
    description: "Preferences, theme & style profile",
    href: "/settings",
    icon: Settings,
  },
];
export default function ActionButton() {
  const fabRef = useRef<HTMLDivElement>(null);
  const [isFabOpen, setIsFabOpen] = useState(false);
  // Close FAB menu when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (fabRef.current && !fabRef.current.contains(event.target as Node)) {
        setIsFabOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);
  return (
    <div ref={fabRef} className="fixed bottom-6 right-6 z-50">
      {/* FAB Menu Popover */}
      {isFabOpen && (
        <div className="absolute bottom-16 right-0 mb-2 w-72 bg-card border border-border shadow-2xl rounded-2xl p-2 z-50 flex flex-col gap-1 animate-in fade-in slide-in-from-bottom-3 duration-200">
          <div className="px-3 py-2 border-b border-border/50 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            Navigation & Menu
          </div>
          {FAB_OPTIONS.map((option, idx) => {
            const OptionIcon = option.icon;
            return (
              <Link
                key={idx}
                href={option.href}
                onClick={() => setIsFabOpen(false)}
                className="flex items-start gap-3 p-2.5 rounded-xl hover:bg-accent transition-colors group"
              >
                <div className="p-2 rounded-lg bg-muted text-foreground group-hover:bg-primary group-hover:text-primary-foreground transition-colors shrink-0">
                  <OptionIcon className="w-4 h-4" />
                </div>
                <div className="flex flex-col">
                  <span className="text-sm font-medium text-foreground group-hover:text-primary transition-colors">
                    {option.title}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {option.description}
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {/* FAB Toggle Button */}
      <button
        type="button"
        onClick={() => setIsFabOpen((prev) => !prev)}
        className="w-13 h-13 rounded-full bg-primary text-primary-foreground shadow-xl hover:shadow-2xl hover:scale-105 active:scale-95 transition-all duration-200 flex items-center justify-center border border-primary/20 cursor-pointer"
        aria-label="Toggle navigation menu"
      >
        {isFabOpen ? <X className="w-6 h-6" /> : <Plus className="w-6 h-6" />}
      </button>
    </div>
  );
}
