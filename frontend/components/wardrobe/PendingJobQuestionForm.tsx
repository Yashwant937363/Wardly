"use client";

import { useState } from "react";
import { HelpCircle, Send, Loader2, CheckCircle2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PendingQuestion } from "@/src/types/wardrobe-item";
import { submitJobUserInput } from "@/src/lib/api/item";
import { notify } from "@/src/lib/notify";

interface PendingJobQuestionFormProps {
  jobId: string;
  questions: PendingQuestion[];
  token?: string;
  onSuccess?: () => void;
}

export default function PendingJobQuestionForm({
  jobId,
  questions,
  token,
  onSuccess,
}: PendingJobQuestionFormProps) {
  // Store answers keyed by question ID
  const [answers, setAnswers] = useState<Record<string, string | string[]>>(() => {
    const initial: Record<string, string | string[]> = {};
    questions.forEach((q) => {
      if (q.answer) {
        initial[q.id] = q.answer;
      }
    });
    return initial;
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  if (!questions || questions.length === 0) return null;

  const handleSingleSelect = (questionId: string, option: string) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: option,
    }));
  };

  const handleMultiSelect = (questionId: string, option: string) => {
    setAnswers((prev) => {
      const current = (prev[questionId] as string[]) || [];
      const updated = current.includes(option)
        ? current.filter((item) => item !== option)
        : [...current, option];
      return {
        ...prev,
        [questionId]: updated,
      };
    });
  };

  const handleTextChange = (questionId: string, value: string) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const formattedAnswers: Record<
        string,
        { question: string; answer: string | string[] }
      > = {};

      questions.forEach((q) => {
        const val = answers[q.id];
        if (
          val !== undefined &&
          val !== null &&
          val !== "" &&
          (!Array.isArray(val) || val.length > 0)
        ) {
          formattedAnswers[q.id] = {
            question: q.question,
            answer: val,
          };
        }
      });

      if (Object.keys(formattedAnswers).length === 0) {
        setSubmitError("Please provide an answer before submitting.");
        setIsSubmitting(false);
        return;
      }

      await submitJobUserInput(
        {
          job_id: jobId,
          answers: formattedAnswers,
        },
        token
      );

      notify("success", "Clarification Submitted", "Job re-queued for AI processing.");
      if (onSuccess) {
        onSuccess();
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit answers.";
      setSubmitError(msg);
      notify("error", "Submission Failed", msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-3 p-4 rounded-2xl bg-amber-500/5 border border-amber-500/20 space-y-4"
    >
      <div className="flex items-center gap-2 text-amber-700 dark:text-amber-400">
        <HelpCircle className="w-4 h-4 shrink-0" />
        <h4 className="text-xs font-semibold uppercase tracking-wider">
          AI Clarification Needed ({questions.length})
        </h4>
      </div>

      <div className="space-y-4">
        {questions.map((q, idx) => {
          const isMulti = q.type === "multiple_choice";
          const hasOptions = Array.isArray(q.options) && q.options.length > 0;
          const currentAnswer = answers[q.id];

          return (
            <div key={q.id || idx} className="space-y-2">
              <label className="block text-xs font-medium text-foreground">
                {q.question}
              </label>

              {q.reason && (
                <p className="text-[11px] text-muted-foreground italic">
                  Note: {q.reason}
                </p>
              )}

              {hasOptions ? (
                <div className="flex flex-wrap gap-2 pt-1">
                  {q.options!.map((option) => {
                    const isSelected = isMulti
                      ? Array.isArray(currentAnswer) && currentAnswer.includes(option)
                      : currentAnswer === option;

                    return (
                      <button
                        key={option}
                        type="button"
                        onClick={() =>
                          isMulti
                            ? handleMultiSelect(q.id, option)
                            : handleSingleSelect(q.id, option)
                        }
                        className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-all cursor-pointer flex items-center gap-1.5 ${
                          isSelected
                            ? "bg-primary text-primary-foreground border-primary shadow-xs"
                            : "bg-background text-foreground border-border/80 hover:border-primary/40 hover:bg-accent/50"
                        }`}
                      >
                        {isSelected && <CheckCircle2 className="w-3.5 h-3.5" />}
                        <span className="capitalize">{option}</span>
                      </button>
                    );
                  })}
                </div>
              ) : (
                <Input
                  type="text"
                  placeholder="Type your response..."
                  value={(currentAnswer as string) || ""}
                  onChange={(e) => handleTextChange(q.id, e.target.value)}
                  className="bg-background text-xs rounded-xl"
                />
              )}
            </div>
          );
        })}
      </div>

      {submitError && (
        <div className="flex items-center gap-2 text-xs text-destructive bg-destructive/10 p-2.5 rounded-xl border border-destructive/20">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{submitError}</span>
        </div>
      )}

      <div className="pt-2 flex justify-end">
        <Button
          type="submit"
          disabled={isSubmitting}
          size="sm"
          className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90 text-xs gap-1.5 px-4"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>Submitting...</span>
            </>
          ) : (
            <>
              <Send className="w-3.5 h-3.5" />
              <span>Submit & Resume AI</span>
            </>
          )}
        </Button>
      </div>
    </form>
  );
}
