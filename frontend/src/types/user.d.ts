export type Style =
  | "casual"
  | "formal"
  | "streetwear"
  | "ethnic"
  | "all"
  | "sportswear";

export type Gender = "male" | "female" | "non_binary" | "prefer_not_to_say";

export type Plan = "free" | "pro";

export type UserRole = "user" | "admin";

export type AuthProvider = "google";

export interface StylePreferences {
  styles: Style[];
  favorite_colors: string[];
}

export interface User {
  email: string;
  username: string;
  avatar_url: string | null;
  gender: Gender | null;
  style_preferences: StylePreferences;
  provider: AuthProvider;
  provider_user_id: string;
  role: UserRole;
  plan: Plan;
  created_at: string;
  updated_at: string;
}
