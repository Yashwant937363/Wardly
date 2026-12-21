export interface ColorInfo {
  name: string;
  rgb: [number, number, number];
  percentage: number;
}

export interface Colors {
  dominant: ColorInfo[];
  primary_color_family: string;
  secondary_color_family?: string | null;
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
  _id?: string;
  id?: string;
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
  image_embeddings?: number[];
  text_embeddings?: number[];
  metadata: Record<string, unknown>;
}

export type JobStage = "preprocessing" | "analysing" | "completed" | string;

export type JobStatus =
  | "queued"
  | "processing"
  | "waiting_for_user"
  | "completed"
  | "failed"
  | "rejected"
  | string;

export interface PendingQuestion {
  id: string;
  question: string;
  type?: "single_choice" | "multiple_choice" | "text" | string;
  options?: string[];
  answer?: string | string[] | null;
  reason?: string;
}

export interface PendingJobItem {
  _id?: string;
  id?: string;
  owner_id?: string;
  image_url: string;
  original_image_url?: string | null;
  cropped_image_url?: string | null;
  stage?: JobStage;
  status: JobStatus;
  preprocessing_attempts_left?: number;
  analysis_attempts_left?: number;
  preprocessing_questions?: PendingQuestion[];
  analysis_questions?: PendingQuestion[];
  attempts?: number;
  attempts_left?: number;
  error?: string[];
  completed_at?: string | null;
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

export interface UserInputAnswerPayload {
  question: string;
  answer: string | string[];
}

export interface SubmitUserInputPayload {
  job_id: string;
  answers: Record<string, UserInputAnswerPayload>;
}

export interface SubmitUserInputResponse {
  message: string;
  job_id: string;
  stage: string;
  status: string;
}
