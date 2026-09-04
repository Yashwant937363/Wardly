"use client";

import Link from "next/link";
import { MessageSquare, Calendar, ArrowRight } from "lucide-react";
import { ConversationItem } from "@/src/types/chat";
import { Card, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

interface ConversationCardProps {
  conversation: ConversationItem;
}

export default function ConversationCard({
  conversation,
}: ConversationCardProps) {
  const formattedDate = conversation.created_at
    ? new Date(conversation.created_at).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "Unknown date";

  return (
    <Card className="hover:border-primary/50 transition-all duration-200 shadow-xs hover:shadow-md group flex flex-col justify-between">
      <CardHeader className="p-5 pb-3">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-primary/10 text-primary group-hover:bg-primary group-hover:text-primary-foreground transition-colors shrink-0">
            <MessageSquare className="w-5 h-5" />
          </div>
          <div className="flex-1 min-w-0">
            <Link href={`/chat/${conversation._id}`}>
              <CardTitle className="text-base font-semibold font-heading truncate group-hover:text-primary transition-colors cursor-pointer hover:underline">
                {conversation.title || "Untitled Conversation"}
              </CardTitle>
            </Link>
            <CardDescription className="flex items-center gap-1.5 text-xs text-muted-foreground mt-1">
              <Calendar className="w-3.5 h-3.5" />
              <span>{formattedDate}</span>
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <CardFooter className="p-4 pt-2 border-t border-border/40 bg-muted/20 flex items-center justify-between">
        <span className="text-xs text-muted-foreground font-mono">
          ID: {conversation._id.substring(0, 8)}...
        </span>
        <Link href={`/chat/${conversation._id}`}>
          <Button
            variant="ghost"
            size="sm"
            className="gap-1.5 text-xs font-medium hover:text-primary cursor-pointer group/btn"
          >
            <span>View Session</span>
            <ArrowRight className="w-3.5 h-3.5 group-hover/btn:translate-x-0.5 transition-transform" />
          </Button>
        </Link>
      </CardFooter>
    </Card>
  );
}
