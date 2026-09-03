import { OutfitSuggestions } from "./outfit";

export interface GenerateOutfitToolResult {
  tool: "generate_outfit";
  data: OutfitSuggestions;
}

export type AgentToolResult =
  | GenerateOutfitToolResult
  | AddClothingToolResult
  | GetWardrobeToolResult;
