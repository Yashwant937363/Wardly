import { createSlice, PayloadAction } from "@reduxjs/toolkit";

enum Appearance {
  Light = "light",
  Dark = "dark",
  System = "system",
}

enum Brand {
  Neutral = "neutral",
  Navy = "navy",
  Burgundy = "burgundy",
}

interface ThemeState {
  appearance: Appearance;
  brand: Brand;
}

const initialState: ThemeState = {
  appearance: Appearance.System,
  brand: Brand.Neutral,
};

const themeSlice = createSlice({
  name: "theme",
  initialState,
  reducers: {
    setAppearance: (state, actions: PayloadAction<Appearance>) => {
      state.appearance = actions.payload;
    },
    setBrand: (state, actions: PayloadAction<Brand>) => {
      state.brand = actions.payload;
    },
  },
});

export default themeSlice.reducer;
export const { setAppearance, setBrand } = themeSlice.actions;
