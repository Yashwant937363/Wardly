import { configureStore } from "@reduxjs/toolkit";
import themeSlice from "@/src/lib/slices/themeSlice";
import notificationSlice from "@/src/lib/slices/notificationSlice";
import userSlice from "@/src/lib/slices/userSlice";

export const makeStore = () => {
  return configureStore({
    reducer: {
      theme: themeSlice,
      notification: notificationSlice,
      user: userSlice,
    },
  });
};

export type AppStore = ReturnType<typeof makeStore>;
// Infer the `RootState` and `AppDispatch` types from the store itself
export type RootState = ReturnType<AppStore["getState"]>;
export type AppDispatch = AppStore["dispatch"];
