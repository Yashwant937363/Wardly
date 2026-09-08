"use client";

import {
  Clock,
  RefreshCw,
  X,
  AlertCircle,
  CheckCircle2,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PendingJobItem } from "@/src/types/wardrobe-item";

interface WardrobePendingModalProps {
  isOpen: boolean;
  onClose: () => void;
  pendingItems: PendingJobItem[];
  isLoading: boolean;
  onRefresh: () => void;
}

export default function WardrobePendingModal({
  isOpen,
  onClose,
  pendingItems,
  isLoading,
  onRefresh,
}: WardrobePendingModalProps) {
  if (!isOpen) return null;

  const getStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case "queued":
        return (
          <Badge
            variant="outline"
            className="bg-amber-500/10 text-amber-600 border-amber-500/30 dark:text-amber-400 gap-1"
          >
            <Clock className="w-3 h-3" />
            Queued
          </Badge>
        );
      case "processing":
        return (
          <Badge
            variant="outline"
            className="bg-primary/10 text-primary border-primary/30 gap-1 animate-pulse"
          >
            <Loader2 className="w-3 h-3 animate-spin" />
            Processing AI Cutout
          </Badge>
        );
      case "completed":
        return (
          <Badge
            variant="outline"
            className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 dark:text-emerald-400 gap-1"
          >
            <CheckCircle2 className="w-3 h-3" />
            Completed
          </Badge>
        );
      case "failed":
        return (
          <Badge
            variant="outline"
            className="bg-destructive/10 text-destructive border-destructive/30 gap-1"
          >
            <AlertCircle className="w-3 h-3" />
            Failed
          </Badge>
        );
      default:
        return (
          <Badge variant="secondary" className="capitalize">
            {status}
          </Badge>
        );
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in duration-200">
      <div className="bg-card border border-border/80 rounded-3xl max-w-xl w-full max-h-[85vh] overflow-y-auto shadow-2xl animate-in zoom-in-95 duration-200 flex flex-col">
        {/* Modal Header */}
        <div className="p-6 pb-4 border-b border-border/50 flex items-center justify-between sticky top-0 bg-card z-10">
          <div className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-2xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center border border-amber-500/20">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-xl font-bold font-heading">
                Pending Upload Items
              </h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                AI segmentation and classification processing status.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              onClick={onRefresh}
              disabled={isLoading}
              className="rounded-full text-muted-foreground hover:text-foreground"
              title="Refresh status"
            >
              <RefreshCw
                className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`}
              />
            </Button>
            <button
              type="button"
              onClick={onClose}
              className="p-2 rounded-full hover:bg-muted text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-4 flex-1">
          {isLoading && pendingItems.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 gap-3 text-muted-foreground">
              <Loader2 className="w-8 h-8 animate-spin text-primary" />
              <span className="text-sm font-medium">
                Fetching pending items...
              </span>
            </div>
          ) : pendingItems.length === 0 ? (
            <div className="text-center py-12 space-y-3">
              <div className="w-14 h-14 rounded-full bg-muted/60 flex items-center justify-center mx-auto text-muted-foreground">
                <CheckCircle2 className="w-7 h-7" />
              </div>
              <h3 className="text-base font-semibold">
                No pending upload jobs
              </h3>
              <p className="text-xs text-muted-foreground max-w-xs mx-auto">
                All uploaded clothing items have completed AI processing and
                added to your closet.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {pendingItems.map((job) => {
                const jobId = job._id || job.id || Math.random().toString();
                return (
                  <div
                    key={jobId}
                    className="flex items-center justify-between p-3.5 rounded-2xl border border-border/80 bg-card/60 hover:bg-accent/40 transition-colors gap-4"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="relative w-14 h-14 rounded-xl bg-muted/50 overflow-hidden shrink-0 border border-border/40">
                        {job.image_url ? (
                          /* eslint-disable-next-line @next/next/no-img-element */
                          <img
                            src={job.image_url}
                            alt="Pending wardrobe item"
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-muted-foreground text-xs font-mono">
                            No Img
                          </div>
                        )}
                      </div>
                      <div className="min-w-0 flex flex-col gap-0.5">
                        <span
                          className="text-xs font-mono text-muted-foreground truncate"
                          title={jobId}
                        >
                          ID: {jobId.slice(-8)}
                        </span>
                        {job.created_at && (
                          <span className="text-[11px] text-muted-foreground">
                            {new Date(job.created_at).toLocaleTimeString([], {
                              hour: "2-digit",
                              minute: "2-digit",
                            })}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="shrink-0">{getStatusBadge(job.status)}</div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-border/50 flex justify-between items-center sticky bottom-0 bg-card">
          <span className="text-xs text-muted-foreground">
            Total Pending: {pendingItems.length}
          </span>
          <Button
            type="button"
            variant="outline"
            onClick={onClose}
            className="rounded-full text-xs"
          >
            Close
          </Button>
        </div>
      </div>
    </div>
  );
}
