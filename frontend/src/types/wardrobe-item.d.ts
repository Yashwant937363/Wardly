export interface ColorInfo {
  name: string;
  rgb: [number, number, number];
  percentage: number;
}

export interface Colors {
  dominant: ColorInfo[];
  primary_color_family: string;
  secondary_color_family: string | null;
}

export interface ImageInfo {
  original_url: string;
  thumbnail_url: string;
  segmented_url: string | null;
}

export interface ConfidenceScores {
  overall?: number;
  category?: number;
  color?: number;
  fabric?: number;
  pattern?: number;
  fit?: number;

  // Allows additional category-specific confidence scores
  [key: string]: number | undefined;
}

export interface WardrobeItemResponse {
  id: string;
  owner_id: string;
  name: string;
  category: string;
  subType: string | null;
  colors: Colors;
  material: string;
  season: string[];
  occasion: string[];
  image: ImageInfo;
  confidence: ConfidenceScores | null;
  metadata: Record<string, unknown>;
}

export interface PendingJobItem {
  _id?: string;
  id?: string;
  owner_id?: string;
  image_url: string;
  status: "queued" | "processing" | "completed" | "failed" | string;
  attempts?: number;
  attempts_left?: number;
  error?: string[];
  created_at?: string;
  updated_at?: string;
}

export interface UploadWardrobeResponse {
  message: string;
  count: number;
  total_size: number;
  jobs: PendingJobItem[];
}

export interface FetchPendingItemsResponse {
  message: string;
  data: PendingJobItem[];
}
