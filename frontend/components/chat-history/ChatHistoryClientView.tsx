"use client";

import { useState, useMemo } from "react";
import Link from "next/link";
import {
  History,
  ArrowLeft,
  Search,
  MessageSquare,
  Sparkles,
  Layers,
} from "lucide-react";
import { ConversationItem } from "@/src/types/chat";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import ConversationCard from "./ConversationCard";
import ConversationDetailModal from "./ConversationDetailModal";

interface ChatHistoryClientViewProps {
  initialConversations: ConversationItem[];
}

export default function ChatHistoryClientView({
  initialConversations,
}: ChatHistoryClientViewProps) {
  const [conversations] = useState<ConversationItem[]>(initialConversations);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedConversation, setSelectedConversation] =
    useState<ConversationItem | null>(null);

  const filteredConversations = useMemo(() => {
    if (!searchQuery.trim()) return conversations;
    const query = searchQuery.toLowerCase();
    return conversations.filter(
      (conv) =>
        conv.title?.toLowerCase().includes(query) ||
        conv._id?.toLowerCase().includes(query),
    );
  }, [conversations, searchQuery]);

  return (
    <div className="min-h-screen w-full max-w-6xl mx-auto py-8 px-4 sm:px-6 flex flex-col gap-8">
      {/* Header */}
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-border/60">
        <div className="flex items-center gap-3">
          <Link href="/wardrobe" aria-label="Back to Wardrobe">
            <Button variant="ghost" size="icon" className="rounded-full">
              <ArrowLeft className="w-5 h-5" />
            </Button>
          </Link>

          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl sm:text-3xl font-bold font-heading flex items-center gap-2 tracking-tight">
                <History className="w-7 h-7 text-primary" />
                Chat History
              </h1>
            </div>
            <p className="text-sm text-muted-foreground mt-0.5">
              Review all your AI styling conversations and outfit
              recommendations.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Link href="/home">
            <Button
              variant="outline"
              size="sm"
              className="gap-2 rounded-full text-xs"
            >
              <Sparkles className="w-4 h-4 text-primary" />
              <span>New AI Chat</span>
            </Button>
          </Link>
          <Link href="/wardrobe">
            <Button
              variant="outline"
              size="sm"
              className="gap-2 rounded-full text-xs"
            >
              <Layers className="w-4 h-4 text-primary" />
              <span>Wardrobe</span>
            </Button>
          </Link>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex flex-col gap-6">
        {/* Search Bar */}
        {conversations.length > 0 && (
          <div className="relative max-w-md">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <Input
              type="text"
              placeholder="Search conversation titles..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 bg-background/50 border-border rounded-xl focus-visible:ring-primary"
            />
          </div>
        )}

        {/* Conversations Grid or Empty State */}
        {filteredConversations.length === 0 ? (
          <Card className="p-8 text-center border-dashed border-2 bg-muted/20 my-4">
            <CardHeader className="pb-3">
              <div className="w-14 h-14 rounded-full bg-muted flex items-center justify-center mx-auto mb-3 text-muted-foreground">
                <MessageSquare className="w-7 h-7" />
              </div>
              <CardTitle className="text-xl font-heading">
                {conversations.length === 0
                  ? "No Chat History Found"
                  : "No Matching Conversations"}
              </CardTitle>
              <CardDescription className="max-w-md mx-auto text-sm mt-1">
                {conversations.length === 0
                  ? "You haven't started any AI styling conversations yet. Ask Wardly AI for outfit recommendations!"
                  : `No conversations matched "${searchQuery}". Try searching for another topic or clear the search.`}
              </CardDescription>
            </CardHeader>
            <CardContent className="pt-2">
              {conversations.length === 0 ? (
                <Link href="/home">
                  <Button className="gap-2 rounded-full">
                    <Sparkles className="w-4 h-4" />
                    <span>Start New Chat</span>
                  </Button>
                </Link>
              ) : (
                <Button variant="outline" onClick={() => setSearchQuery("")}>
                  Clear Search
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredConversations.map((conv) => (
              <ConversationCard
                key={conv._id}
                conversation={conv}
                onSelect={(selected) => setSelectedConversation(selected)}
              />
            ))}
          </div>
        )}
      </main>

      {/* Modal for viewing conversation message history */}
      <ConversationDetailModal
        conversation={selectedConversation}
        isOpen={Boolean(selectedConversation)}
        onClose={() => setSelectedConversation(null)}
      />
    </div>
  );
}
