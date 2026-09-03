"use client";

import { ChangeEvent, DragEvent, useRef } from "react";
import {
  Upload,
  Image as ImageIcon,
  X,
  Plus,
  CheckCircle2,
  Trash2,
  Loader2,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/button";

export interface UploadFilePreview {
  id: string;
  file: File;
  previewUrl: string;
}

interface WardrobeUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  selectedFiles: UploadFilePreview[];
  onFileSelect: (files: FileList | null) => void;
  onRemoveFile: (id: string) => void;
  onClearAll: () => void;
  onUpload: () => void;
  isDragging: boolean;
  onDragOver: (e: DragEvent<HTMLDivElement>) => void;
  onDragLeave: (e: DragEvent<HTMLDivElement>) => void;
  onDrop: (e: DragEvent<HTMLDivElement>) => void;
  isUploading?: boolean;
  uploadSuccess?: boolean;
  uploadError?: string | null;
}

export default function WardrobeUploadModal({
  isOpen,
  onClose,
  selectedFiles,
  onFileSelect,
  onRemoveFile,
  onClearAll,
  onUpload,
  isDragging,
  onDragOver,
  onDragLeave,
  onDrop,
  isUploading = false,
  uploadSuccess = false,
  uploadError = null,
}: WardrobeUploadModalProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    onFileSelect(e.target.files);
    if (e.target) e.target.value = "";
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in duration-200">
      <div className="bg-card border border-border/80 rounded-3xl max-w-2xl w-full max-h-[90vh] overflow-y-auto shadow-2xl animate-in zoom-in-95 duration-200 flex flex-col">
        <div className="p-6 pb-4 border-b border-border/50 flex items-center justify-between sticky top-0 bg-card z-10">
          <div>
            <h2 className="text-xl font-bold font-heading flex items-center gap-2">
              <Upload className="w-5 h-5 text-primary" />
              Upload Clothes List
            </h2>
            <p className="text-xs text-muted-foreground mt-0.5">
              Select or drag up to 10 clothing images to process via Wardly AI queue.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={isUploading}
            className="p-2 rounded-full hover:bg-muted text-muted-foreground hover:text-foreground transition-colors cursor-pointer disabled:opacity-50"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-6 flex-1">
          {/* Dropzone */}
          <div
            onDragOver={onDragOver}
            onDragLeave={onDragLeave}
            onDrop={onDrop}
            onClick={() => !isUploading && fileInputRef.current?.click()}
            className={`relative border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-200 flex flex-col items-center justify-center gap-3 ${
              isDragging
                ? "border-primary bg-primary/5 scale-[1.005]"
                : "border-border/80 hover:border-primary/50 hover:bg-muted/30"
            } ${isUploading ? "pointer-events-none opacity-60" : ""}`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              multiple
              onChange={handleInputChange}
              className="hidden"
            />
            <div className="w-14 h-14 rounded-2xl bg-primary/10 border border-primary/20 text-primary flex items-center justify-center shadow-xs">
              <ImageIcon className="w-7 h-7" />
            </div>
            <div>
              <p className="text-base font-semibold text-foreground">
                Click to browse or drop images here
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                PNG, JPG, WEBP up to 10MB each (max 10 files, 50MB total).
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="rounded-full mt-1 pointer-events-none"
            >
              <Plus className="w-4 h-4 mr-1.5 text-primary" />
              Select Image Files
            </Button>
          </div>

          {/* Upload Error Banner */}
          {uploadError && (
            <div className="flex items-center gap-3 p-4 bg-destructive/10 border border-destructive/30 text-destructive rounded-2xl animate-in fade-in slide-in-from-top-2">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span className="text-sm font-medium">{uploadError}</span>
            </div>
          )}

          {/* Upload Success Banner */}
          {uploadSuccess && (
            <div className="flex items-center gap-3 p-4 bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 rounded-2xl animate-in fade-in slide-in-from-top-2">
              <CheckCircle2 className="w-5 h-5 shrink-0" />
              <span className="text-sm font-medium">
                Images uploaded successfully! Added to pending AI processing queue.
              </span>
            </div>
          )}

          {/* Selected Files Preview Grid */}
          {selectedFiles.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Selected Images ({selectedFiles.length}/10)
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onClearAll}
                  disabled={isUploading}
                  className="text-xs text-destructive hover:text-destructive hover:bg-destructive/10 rounded-full"
                >
                  <Trash2 className="w-3.5 h-3.5 mr-1" />
                  Clear All
                </Button>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3 max-h-60 overflow-y-auto p-1">
                {selectedFiles.map((item) => (
                  <div
                    key={item.id}
                    className="group relative rounded-2xl border border-border/80 bg-card overflow-hidden shadow-xs hover:shadow-md transition-all flex flex-col"
                  >
                    <div className="relative aspect-square w-full bg-muted/40">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={item.previewUrl}
                        alt={item.file.name}
                        className="w-full h-full object-cover"
                      />
                      {!isUploading && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onRemoveFile(item.id);
                          }}
                          className="absolute top-2 right-2 p-1.5 rounded-full bg-background/80 backdrop-blur-xs text-foreground hover:text-destructive hover:bg-destructive/20 transition-all border border-border/40 cursor-pointer"
                          title="Remove image"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                    <div className="p-2 flex flex-col justify-between flex-1 text-xs">
                      <span
                        className="font-medium text-foreground truncate"
                        title={item.file.name}
                      >
                        {item.file.name}
                      </span>
                      <span className="text-[10px] text-muted-foreground mt-0.5">
                        {(item.file.size / (1024 * 1024)).toFixed(2)} MB
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="p-4 border-t border-border/50 flex justify-end gap-3 sticky bottom-0 bg-card">
          <Button
            type="button"
            variant="ghost"
            onClick={onClose}
            disabled={isUploading}
            className="rounded-full text-xs"
          >
            Cancel
          </Button>
          <Button
            type="button"
            disabled={selectedFiles.length === 0 || isUploading}
            onClick={onUpload}
            className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90 font-medium px-6 disabled:opacity-40"
          >
            {isUploading ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Uploading...
              </>
            ) : (
              <>
                <Upload className="w-4 h-4 mr-2" />
                Upload ({selectedFiles.length}) Images
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
