"use client";

import {
  Clock,
  RefreshCw,
  X,
  CheckCircle2,
  Loader2,
  HelpCircle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { PendingJobItem } from "@/src/types/wardrobe-item";
import PendingJobCard from "./PendingJobCard";

interface WardrobePendingModalProps {
  isOpen: boolean;
  onClose: () => void;
  pendingItems: PendingJobItem[];
  isLoading: boolean;
  onRefresh: () => void;
  token?: string;
}

export default function WardrobePendingModal({
  isOpen,
  onClose,
  pendingItems,
  isLoading,
  onRefresh,
  token,
}: WardrobePendingModalProps) {
  if (!isOpen) return null;

  const waitingCount = pendingItems.filter(
    (job) => job.status === "waiting_for_user"
  ).length;

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in duration-200">
      <div className="bg-card border border-border/80 rounded-3xl max-w-3xl w-full max-h-[90vh] shadow-2xl animate-in zoom-in-95 duration-200 flex flex-col overflow-hidden">
        {/* Modal Header */}
        <div className="p-5 sm:p-6 pb-4 border-b border-border/50 flex items-center justify-between sticky top-0 bg-card z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center border border-amber-500/20 shrink-0">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg sm:text-xl font-bold font-heading">
                  Pending Upload Jobs
                </h2>
                {waitingCount > 0 && (
                  <span className="px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-700 dark:text-amber-400 text-xs font-semibold flex items-center gap-1">
                    <HelpCircle className="w-3 h-3" />
                    {waitingCount} Action Needed
                  </span>
                )}
              </div>
              <p className="text-xs text-muted-foreground mt-0.5">
                AI background removal, classification, and clarifying questions.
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
        <div className="p-4 sm:p-6 space-y-4 flex-1 overflow-y-auto">
          {isLoading && pendingItems.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 gap-3 text-muted-foreground">
              <Loader2 className="w-8 h-8 animate-spin text-primary" />
              <span className="text-sm font-medium">
                Fetching pending upload jobs...
              </span>
            </div>
          ) : pendingItems.length === 0 ? (
            <div className="text-center py-16 space-y-3">
              <div className="w-14 h-14 rounded-full bg-muted/60 flex items-center justify-center mx-auto text-muted-foreground">
                <CheckCircle2 className="w-7 h-7 text-emerald-500" />
              </div>
              <h3 className="text-base font-semibold">
                No pending upload jobs
              </h3>
              <p className="text-xs text-muted-foreground max-w-xs mx-auto">
                All uploaded clothing items have completed AI processing and
                been added to your closet.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {pendingItems.map((job) => {
                const jobId = job._id || job.id || Math.random().toString();
                return (
                  <PendingJobCard
                    key={jobId}
                    job={job}
                    token={token}
                    onRefresh={onRefresh}
                  />
                );
              })}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-border/50 flex justify-between items-center bg-card shrink-0">
          <span className="text-xs text-muted-foreground">
            Total Pending: <strong className="text-foreground">{pendingItems.length}</strong>
          </span>
          <Button
            type="button"
            variant="outline"
            onClick={onClose}
            className="rounded-full text-xs px-5"
          >
            Close
          </Button>
        </div>
      </div>
    </div>
  );
}
