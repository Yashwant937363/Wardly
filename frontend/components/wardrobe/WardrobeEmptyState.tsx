"use client";

import { Shirt, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface WardrobeEmptyStateProps {
  hasItems: boolean;
  onOpenUpload: () => void;
  onClearFilters: () => void;
}

export default function WardrobeEmptyState({
  hasItems,
  onOpenUpload,
  onClearFilters,
}: WardrobeEmptyStateProps) {
  return (
    <Card className="p-12 text-center border-dashed border-border/80 bg-card/50 rounded-3xl">
      <CardHeader className="p-0 flex flex-col items-center gap-3">
        <div className="w-16 h-16 rounded-full bg-primary/10 text-primary flex items-center justify-center">
          <Shirt className="w-8 h-8" />
        </div>
        <CardTitle className="text-xl font-heading font-bold">
          {!hasItems
            ? "Your wardrobe is empty"
            : "No matching clothing items found"}
        </CardTitle>
        <CardDescription className="max-w-md text-sm">
          {!hasItems
            ? "Start building your digital closet by uploading photos of your tops, bottoms, shoes, and accessories using the upload button."
            : "Try adjusting your search terms or clearing your filters to see more wardrobe items."}
        </CardDescription>
      </CardHeader>
      <CardContent className="pt-6">
        {!hasItems ? (
          <Button
            onClick={onOpenUpload}
            className="rounded-full bg-primary text-primary-foreground hover:bg-primary/90"
          >
            <Upload className="w-4 h-4 mr-2" />
            Upload Clothes
          </Button>
        ) : (
          <Button
            variant="outline"
            onClick={onClearFilters}
            className="rounded-full"
          >
            Clear All Filters
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
