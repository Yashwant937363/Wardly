export interface OutfitItemRef {
  item_id: string;
  category: string;
  reason: string;
  image_url: string | null;
}

export interface OutfitCombination {
  title: string;
  items: OutfitItemRef[];
  styling_notes: string;
}

export interface OutfitSuggestions {
  combinations: OutfitCombination[];
}
