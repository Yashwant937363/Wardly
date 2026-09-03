"use cl";
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Toaster } from "sonner";
import ThemeSync from "@/components/theme-sync";
import { Provider } from "react-redux";
import StoreProvider from "@/components/store-provider";
import { SessionProvider } from "next-auth/react";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "Wardly",
    template: "%s | Wardly",
  },
  description:
    "Wardly is your AI Fashion Agent. Organize your wardrobe, plan outfits, pack smarter, and get personalized style recommendations powered by AI.",
  keywords: [
    "Wardly",
    "AI Fashion",
    "Wardrobe",
    "Outfit Planner",
    "AI Stylist",
    "Packing Assistant",
    "Fashion AI",
  ],
  authors: [
    {
      name: "Wardly",
    },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased bg-background text-foreground min-h-screen justify-items-center px-5`}
      >
        <SessionProvider>
          <StoreProvider>
            {children}
            <Toaster richColors position="top-right" />
            <ThemeSync />
          </StoreProvider>
        </SessionProvider>
      </body>
    </html>
  );
}
