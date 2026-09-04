"use client";

import { User, Bot, Sparkles, Shirt } from "lucide-react";
import Image from "next/image";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ChatMessage } from "@/src/types/chat";
import { OutfitSuggestions, OutfitCombination } from "@/src/types/outfit";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

interface ChatMessageItemProps {
  message: ChatMessage;
}

export default function ChatMessageItem({ message }: ChatMessageItemProps) {
  const isUser = message.role === "user";
  const formattedTime = message.created_at
    ? new Date(message.created_at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      })
    : "";

  return (
    <div
      className={`flex gap-3 sm:gap-4 my-4 animate-in fade-in slide-in-from-bottom-2 duration-300 ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {/* Role Avatar */}
      <div
        className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 shadow-xs ${
          isUser
            ? "bg-primary text-primary-foreground"
            : "bg-card border border-primary/20 text-primary"
        }`}
      >
        {isUser ? <User className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
      </div>

      {/* Message Content Container */}
      <div
        className={`flex flex-col max-w-[88%] sm:max-w-[80%] ${
          isUser ? "items-end" : "items-start"
        }`}
      >
        {/* Header Title for Assistant */}
        {!isUser && (
          <div className="flex items-center gap-1.5 text-xs font-semibold text-muted-foreground mb-1.5 px-1">
            <Sparkles className="w-3.5 h-3.5 text-primary" />
            <span>Wardly AI</span>
          </div>
        )}

        {/* Bubble */}
        <div
          className={`p-4 rounded-2xl text-sm leading-relaxed ${
            isUser
              ? "bg-primary text-primary-foreground rounded-tr-xs shadow-md"
              : "bg-card text-card-foreground border border-border/80 rounded-tl-xs shadow-xs"
          }`}
        >
          {message.content &&
            (isUser ? (
              <p className="whitespace-pre-wrap wrap-break-word">
                {message.content}
              </p>
            ) : (
              <div className="prose prose-sm dark:prose-invert max-w-none text-foreground leading-relaxed [&_p]:mb-2.5 [&_p:last-child]:mb-0 [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:mb-2.5 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:mb-2.5 [&_h1]:text-base [&_h1]:font-bold [&_h2]:text-sm [&_h2]:font-bold [&_h3]:text-sm [&_h3]:font-semibold [&_code]:bg-muted [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:rounded [&_code]:font-mono [&_code]:text-xs [&_blockquote]:border-l-2 [&_blockquote]:border-primary/40 [&_blockquote]:pl-3 [&_blockquote]:italic">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {message.content}
                </ReactMarkdown>
              </div>
            ))}

          {/* Render Tool Calls (e.g. Outfit Generation Results) */}
          {message.tool_calls && message.tool_calls.length > 0 && (
            <div className="mt-4 space-y-4">
              {message.tool_calls.map((toolCall, idx) => {
                if (
                  toolCall.name === "generate_outfit" ||
                  toolCall.result?.tool === "generate_outfit"
                ) {
                  const suggestions = toolCall.result
                    ?.data as OutfitSuggestions;
                  if (suggestions?.combinations) {
                    return (
                      <div key={idx} className="space-y-4 pt-2">
                        {suggestions.combinations.map(
                          (combo: OutfitCombination, cIdx: number) => (
                            <Card
                              key={cIdx}
                              className="border border-primary/20 bg-muted/30 overflow-hidden shadow-xs p-0"
                            >
                              <CardHeader className="p-4 pb-2 bg-primary/5">
                                <CardTitle className="text-sm font-semibold font-heading flex items-center gap-2 text-foreground">
                                  <Shirt className="w-4 h-4 text-primary" />
                                  <span>{combo.title}</span>
                                </CardTitle>
                              </CardHeader>
                              <CardContent className="p-4 space-y-3">
                                {/* Items list */}
                                {combo.items && combo.items.length > 0 && (
                                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                    {combo.items.map((item, itemIdx) => (
                                      <div
                                        key={itemIdx}
                                        className="flex items-center gap-3 p-2.5 rounded-xl bg-card border border-border/60"
                                      >
                                        {item.image_url ? (
                                          <div className="relative w-12 h-12 rounded-lg overflow-hidden bg-muted/50 shrink-0 border">
                                            <Image
                                              src={item.image_url}
                                              alt={item.category || "Item"}
                                              fill
                                              className="object-cover"
                                            />
                                          </div>
                                        ) : (
                                          <div className="w-12 h-12 rounded-lg bg-muted/60 flex items-center justify-center text-muted-foreground shrink-0">
                                            <Shirt className="w-5 h-5" />
                                          </div>
                                        )}
                                        <div className="min-w-0 flex-1">
                                          <Badge
                                            variant="secondary"
                                            className="text-[10px] uppercase font-mono px-1.5 py-0 mb-0.5"
                                          >
                                            {item.category}
                                          </Badge>
                                          <p className="text-xs text-muted-foreground line-clamp-2">
                                            {item.reason}
                                          </p>
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                )}

                                {/* Styling Notes */}
                                {combo.styling_notes && (
                                  <div className="p-3 rounded-xl bg-primary/10 border border-primary/20 text-xs text-foreground/90">
                                    <span className="font-semibold text-primary">
                                      Styling Tip:{" "}
                                    </span>
                                    {combo.styling_notes}
                                  </div>
                                )}
                              </CardContent>
                            </Card>
                          ),
                        )}
                      </div>
                    );
                  }
                }
                return null;
              })}
            </div>
          )}
        </div>

        {/* Timestamp */}
        {formattedTime && (
          <span className="text-[10px] text-muted-foreground mt-1 px-1">
            {formattedTime}
          </span>
        )}
      </div>
    </div>
  );
}
