"use client";

import { useState, DragEvent, useMemo, useCallback } from "react";
import { Upload } from "lucide-react";
import { useSession } from "next-auth/react";
import {
  WardrobeItemResponse,
  PendingJobItem,
} from "@/src/types/wardrobe-item";
import {
  uploadWardrobeItems,
  getPendingWardrobeItems,
} from "@/src/lib/api/item";
import WardrobeHeader from "./WardrobeHeader";
import WardrobeItemCard from "./WardrobeItemCard";
import WardrobeFilterToolbar from "./WardrobeFilterToolbar";
import WardrobeEmptyState from "./WardrobeEmptyState";
import WardrobeUploadModal, { UploadFilePreview } from "./WardrobeUploadModal";
import WardrobePendingModal from "./WardrobePendingModal";

interface WardrobeClientViewProps {
  initialItems: WardrobeItemResponse[];
  initialPendingItems?: PendingJobItem[];
  user?: {
    name?: string | null;
    email?: string | null;
    image?: string | null;
  };
}

export default function WardrobeClientView({
  initialItems,
  initialPendingItems = [],
}: WardrobeClientViewProps) {
  const { data: session } = useSession();
  const token = session?.backendAccessToken;

  // Items state
  const [items] = useState<WardrobeItemResponse[]>(initialItems);

  // Pending Items state (initialized from Server Component SSR)
  const [pendingItems, setPendingItems] = useState<PendingJobItem[]>(
    initialPendingItems
  );
  const [isPendingModalOpen, setIsPendingModalOpen] = useState(false);
  const [isFetchingPending, setIsFetchingPending] = useState(false);

  // Upload modal & files state
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<UploadFilePreview[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Filtering & Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [selectedSeason, setSelectedSeason] = useState<string>("All");

  // Re-fetch pending upload jobs on demand (e.g. after upload or manual refresh)
  const fetchPending = useCallback(async () => {
    setIsFetchingPending(true);
    try {
      const jobs = await getPendingWardrobeItems(token);
      setPendingItems(jobs);
    } catch (err) {
      console.error("Failed to fetch pending items:", err);
    } finally {
      setIsFetchingPending(false);
    }
  }, [token]);

  // Handle image file selection
  const handleFileSelect = (files: FileList | null) => {
    if (!files || files.length === 0) return;

    const newPreviews: UploadFilePreview[] = Array.from(files)
      .filter((file) => file.type.startsWith("image/"))
      .map((file) => ({
        id: `${file.name}-${Date.now()}-${Math.random().toString(36).substr(2, 5)}`,
        file,
        previewUrl: URL.createObjectURL(file),
      }));

    setSelectedFiles((prev) => [...prev, ...newPreviews]);
    setUploadSuccess(false);
    setUploadError(null);
  };

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    handleFileSelect(e.dataTransfer.files);
  };

  const removeSelectedFile = (id: string) => {
    setSelectedFiles((prev) => {
      const fileToRemove = prev.find((item) => item.id === id);
      if (fileToRemove) {
        URL.revokeObjectURL(fileToRemove.previewUrl);
      }
      return prev.filter((item) => item.id !== id);
    });
  };

  const clearAllSelectedFiles = () => {
    selectedFiles.forEach((file) => URL.revokeObjectURL(file.previewUrl));
    setSelectedFiles([]);
  };

  const handleActualUpload = async () => {
    if (selectedFiles.length === 0) return;

    setIsUploading(true);
    setUploadError(null);
    setUploadSuccess(false);

    try {
      const rawFiles = selectedFiles.map((sf) => sf.file);
      const result = await uploadWardrobeItems(rawFiles, token);

      setUploadSuccess(true);
      if (result.jobs && result.jobs.length > 0) {
        setPendingItems((prev) => [...result.jobs, ...prev]);
      }
      fetchPending();

      setTimeout(() => {
        clearAllSelectedFiles();
        setUploadSuccess(false);
        setIsUploadModalOpen(false);
      }, 1500);
    } catch (err: unknown) {
      const errorMsg =
        err instanceof Error
          ? err.message
          : "Failed to upload items. Please check your backend connection.";
      setUploadError(errorMsg);
    } finally {
      setIsUploading(false);
    }
  };

  const handleCloseUploadModal = () => {
    if (isUploading) return;
    setIsUploadModalOpen(false);
    setUploadError(null);
    setUploadSuccess(false);
    clearAllSelectedFiles();
  };

  // Derive categories for filter bar
  const categories = useMemo(() => {
    const set = new Set<string>();
    items.forEach((item) => {
      if (item.category) set.add(item.category);
    });
    return ["All", ...Array.from(set)];
  }, [items]);

  const seasons = ["All", "Spring", "Summer", "Autumn", "Winter"];

  // Filtered Items
  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      const matchesSearch =
        searchQuery.trim() === "" ||
        item.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (item.subType &&
          item.subType.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (item.material &&
          item.material.toLowerCase().includes(searchQuery.toLowerCase()));

      const matchesCategory =
        selectedCategory === "All" ||
        item.category.toLowerCase() === selectedCategory.toLowerCase();

      const matchesSeason =
        selectedSeason === "All" ||
        (item.season &&
          item.season.some(
            (s) => s.toLowerCase() === selectedSeason.toLowerCase()
          ));

      return matchesSearch && matchesCategory && matchesSeason;
    });
  }, [items, searchQuery, selectedCategory, selectedSeason]);

  return (
    <div className="min-h-screen w-full max-w-7xl mx-auto py-8 px-4 sm:px-6 flex flex-col gap-8 relative">
      {/* Header Navigation */}
      <WardrobeHeader
        itemsLength={items.length}
        pendingCount={pendingItems.length}
        onOpenPending={() => {
          setIsPendingModalOpen(true);
        }}
      />

      {/* Main Content Area */}
      <main className="flex flex-col gap-8">
        {/* Filter & Search Toolbar */}
        <WardrobeFilterToolbar
          searchQuery={searchQuery}
          setSearchQuery={setSearchQuery}
          selectedCategory={selectedCategory}
          setSelectedCategory={setSelectedCategory}
          selectedSeason={selectedSeason}
          setSelectedSeason={setSelectedSeason}
          categories={categories}
          seasons={seasons}
          filteredCount={filteredItems.length}
          totalCount={items.length}
        />

        {/* Wardrobe Items Display Grid */}
        <section>
          {filteredItems.length === 0 ? (
            <WardrobeEmptyState
              hasItems={items.length > 0}
              onOpenUpload={() => setIsUploadModalOpen(true)}
              onClearFilters={() => {
                setSelectedCategory("All");
                setSelectedSeason("All");
                setSearchQuery("");
              }}
            />
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {filteredItems.map((item, index) => {
                const itemId = item.id || `item-${index}`;
                return <WardrobeItemCard item={item} key={itemId} />;
              })}
            </div>
          )}
        </section>
      </main>

      {/* Bottom-Right Floating Action Button (FAB) for Uploading Images */}
      <div className="fixed bottom-6 right-6 z-40">
        <button
          type="button"
          onClick={() => setIsUploadModalOpen(true)}
          className="flex items-center gap-2.5 px-5 py-3.5 rounded-full bg-primary text-primary-foreground shadow-2xl hover:bg-primary/90 hover:scale-105 active:scale-95 transition-all duration-200 border border-primary/20 cursor-pointer font-medium text-sm"
          aria-label="Upload clothes list"
        >
          <Upload className="w-5 h-5" />
          <span>Upload Clothes</span>
        </button>
      </div>

      {/* Upload Images Modal */}
      <WardrobeUploadModal
        isOpen={isUploadModalOpen}
        onClose={handleCloseUploadModal}
        selectedFiles={selectedFiles}
        onFileSelect={handleFileSelect}
        onRemoveFile={removeSelectedFile}
        onClearAll={clearAllSelectedFiles}
        onUpload={handleActualUpload}
        isDragging={isDragging}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        isUploading={isUploading}
        uploadSuccess={uploadSuccess}
        uploadError={uploadError}
      />

      {/* Pending Upload Jobs Modal */}
      <WardrobePendingModal
        isOpen={isPendingModalOpen}
        onClose={() => setIsPendingModalOpen(false)}
        pendingItems={pendingItems}
        isLoading={isFetchingPending}
        onRefresh={fetchPending}
        token={token}
      />
    </div>
  );
}
