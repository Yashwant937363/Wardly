"use client";

import { useAppSelector } from "@/src/lib/hooks";
import { useEffect } from "react";

export default function ThemeSync() {
  const { appearance, brand } = useAppSelector((state) => state.theme);

  useEffect(() => {
    document.documentElement.dataset.theme = brand;
  }, [brand]);

  useEffect(() => {
    document.documentElement.classList.remove("light", "dark");

    if (appearance === "dark") {
      document.documentElement.classList.add("dark");
    } else if (appearance === "light") {
      document.documentElement.classList.add("light");
    } else {
      const prefersDark = window.matchMedia(
        "(prefers-color-scheme: dark)",
      ).matches;

      document.documentElement.classList.add(prefersDark ? "dark" : "light");
    }
  }, [appearance]);

  return null;
}
