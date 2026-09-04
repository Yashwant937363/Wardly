import Link from "next/link";
import { Button } from "../ui/button";
import { ArrowLeft, Clock, History, Layers } from "lucide-react";
import { Badge } from "../ui/badge";

interface WardrobeHeaderProps {
  itemsLength: number;
  pendingCount?: number;
  onOpenPending?: () => void;
}

export default function WardrobeHeader({
  itemsLength,
  pendingCount = 0,
  onOpenPending,
}: WardrobeHeaderProps) {
  return (
    <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-border/60">
      <div className="flex items-center gap-3">
        <Link href="/home" aria-label="Back to Home">
          <Button variant="ghost" size="icon" className="rounded-full">
            <ArrowLeft className="w-5 h-5" />
          </Button>
        </Link>
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl sm:text-3xl font-bold font-heading flex items-center gap-2 tracking-tight">
              <Layers className="w-7 h-7 text-primary" />
              My Wardrobe
            </h1>
            <Badge variant="secondary" className="font-mono text-xs">
              {itemsLength} {itemsLength === 1 ? "Item" : "Items"}
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground mt-0.5">
            Explore and manage your digitized garments, colors, and collections.
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5 flex-wrap sm:flex-nowrap">
        <Link href="/chat/history">
          <Button
            variant="outline"
            size="sm"
            className="rounded-full gap-2 text-xs cursor-pointer hover:bg-accent transition-all"
          >
            <History className="w-4 h-4 text-primary" />
            <span>Chat History</span>
          </Button>
        </Link>

        {onOpenPending && pendingCount > 0 && (
          <Button
            variant="outline"
            size="sm"
            onClick={onOpenPending}
            className="rounded-full gap-2 text-xs border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400 hover:bg-amber-500/20 transition-all cursor-pointer"
          >
            <Clock className="w-4 h-4" />
            <span>Pending Items</span>
            <Badge className="bg-amber-500 text-white text-[10px] px-1.5 py-0 rounded-full font-mono">
              {pendingCount}
            </Badge>
          </Button>
        )}
      </div>
    </header>
  );
}

