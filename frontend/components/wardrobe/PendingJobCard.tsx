"use client";

import { useState } from "react";
import {
  Clock,
  Loader2,
  CheckCircle2,
  AlertCircle,
  XCircle,
  HelpCircle,
  Maximize2,
  X,
  Layers,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { PendingJobItem } from "@/src/types/wardrobe-item";
import PendingJobQuestionForm from "./PendingJobQuestionForm";

interface PendingJobCardProps {
  job: PendingJobItem;
  token?: string;
  onRefresh: () => void;
}

export default function PendingJobCard({
  job,
  token,
  onRefresh,
}: PendingJobCardProps) {
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);

  const jobId = job._id || job.id || Math.random().toString();
  const displayImage =
    job.cropped_image_url || job.image_url || job.original_image_url;

  // Combine preprocessing and analysis questions if any exist
  const allQuestions = [
    ...(job.preprocessing_questions || []),
    ...(job.analysis_questions || []),
  ];

  const renderStatusBadge = () => {
    const statusStr = (job.status || "queued").toLowerCase();

    switch (statusStr) {
      case "waiting_for_user":
        return (
          <Badge
            variant="outline"
            className="bg-amber-500/10 text-amber-600 border-amber-500/30 dark:text-amber-400 gap-1 text-xs px-2.5 py-1"
          >
            <HelpCircle className="w-3.5 h-3.5" />
            Waiting for Input
          </Badge>
        );
      case "processing":
        return (
          <Badge
            variant="outline"
            className="bg-primary/10 text-primary border-primary/30 gap-1 animate-pulse text-xs px-2.5 py-1"
          >
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            Processing AI
          </Badge>
        );
      case "queued":
        return (
          <Badge
            variant="outline"
            className="bg-blue-500/10 text-blue-600 border-blue-500/30 dark:text-blue-400 gap-1 text-xs px-2.5 py-1"
          >
            <Clock className="w-3.5 h-3.5" />
            Queued
          </Badge>
        );
      case "completed":
        return (
          <Badge
            variant="outline"
            className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 dark:text-emerald-400 gap-1 text-xs px-2.5 py-1"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            Completed
          </Badge>
        );
      case "rejected":
        return (
          <Badge
            variant="outline"
            className="bg-rose-500/10 text-rose-600 border-rose-500/30 dark:text-rose-400 gap-1 text-xs px-2.5 py-1"
          >
            <XCircle className="w-3.5 h-3.5" />
            Rejected (Non-clothing)
          </Badge>
        );
      case "failed":
        return (
          <Badge
            variant="outline"
            className="bg-destructive/10 text-destructive border-destructive/30 gap-1 text-xs px-2.5 py-1"
          >
            <AlertCircle className="w-3.5 h-3.5" />
            Failed
          </Badge>
        );
      default:
        return (
          <Badge variant="secondary" className="capitalize text-xs px-2.5 py-1">
            {job.status}
          </Badge>
        );
    }
  };

  return (
    <div className="rounded-3xl border border-border/80 bg-card p-4 sm:p-5 shadow-sm space-y-4 hover:border-primary/30 transition-all duration-200">
      {/* Top Header Row */}
      <div className="flex items-center justify-between gap-3 flex-wrap border-b border-border/40 pb-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-mono font-medium text-muted-foreground bg-muted/60 px-2 py-0.5 rounded-lg border border-border/40">
            ID: {jobId.slice(-8)}
          </span>
          {job.stage && (
            <span className="flex items-center gap-1 text-xs text-muted-foreground capitalize">
              <Layers className="w-3 h-3 text-primary" />
              Stage: {job.stage}
            </span>
          )}
        </div>
        <div>{renderStatusBadge()}</div>
      </div>

      {/* Main Content Area: Large Responsive Image & Meta Info */}
      <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 items-start">
        {/* Good sized image display */}
        <div className="sm:col-span-5 relative group rounded-2xl bg-muted/40 border border-border/60 overflow-hidden aspect-square sm:aspect-4/3 w-full flex items-center justify-center">
          {displayImage ? (
            <>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={displayImage}
                alt="Pending wardrobe item"
                className="w-full h-full object-contain p-2 group-hover:scale-105 transition-transform duration-300"
              />
              <button
                type="button"
                onClick={() => setIsPreviewOpen(true)}
                className="absolute bottom-2 right-2 p-2 rounded-xl bg-background/80 backdrop-blur-xs text-foreground hover:bg-background shadow-sm border border-border/40 cursor-pointer opacity-90 hover:opacity-100 transition-opacity"
                title="View full size image"
              >
                <Maximize2 className="w-4 h-4" />
              </button>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center text-muted-foreground p-6 text-center gap-1.5">
              <AlertCircle className="w-8 h-8 stroke-1 text-muted-foreground" />
              <span className="text-xs font-medium">No Image Available</span>
            </div>
          )}
        </div>

        {/* Job Details & Metadata */}
        <div className="sm:col-span-7 space-y-3 flex flex-col justify-between h-full">
          <div className="space-y-2 text-xs">
            {job.created_at && (
              <div className="flex justify-between text-muted-foreground">
                <span>Uploaded:</span>
                <span className="font-medium text-foreground">
                  {new Date(job.created_at).toLocaleString([], {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })}
                </span>
              </div>
            )}

            {job.preprocessing_attempts_left !== undefined && (
              <div className="flex justify-between text-muted-foreground">
                <span>Preprocessing Attempts Left:</span>
                <span className="font-medium text-foreground">
                  {job.preprocessing_attempts_left}
                </span>
              </div>
            )}

            {job.analysis_attempts_left !== undefined && (
              <div className="flex justify-between text-muted-foreground">
                <span>Analysis Attempts Left:</span>
                <span className="font-medium text-foreground">
                  {job.analysis_attempts_left}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Clarification Questions Form (if waiting_for_user or has questions) */}
      {(job.status === "waiting_for_user" || allQuestions.length > 0) && (
        <PendingJobQuestionForm
          jobId={jobId}
          questions={allQuestions}
          token={token}
          onSuccess={onRefresh}
        />
      )}

      {/* Lightbox Modal for Full-Size Image Preview */}
      {isPreviewOpen && displayImage && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in duration-200">
          <div className="relative max-w-4xl w-full max-h-[90vh] flex flex-col items-center justify-center">
            <button
              type="button"
              onClick={() => setIsPreviewOpen(false)}
              className="absolute -top-10 right-0 text-white hover:text-gray-300 p-2 rounded-full cursor-pointer"
            >
              <X className="w-6 h-6" />
            </button>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={displayImage}
              alt="Full size wardrobe item preview"
              className="max-w-full max-h-[85vh] object-contain rounded-2xl shadow-2xl border border-white/10"
            />
          </div>
        </div>
      )}
    </div>
  );
}
