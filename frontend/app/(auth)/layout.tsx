import type { ReactNode } from "react";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="relative min-h-screen bg-background w-full">
      {/* Background Grid */}
      <div
        className="absolute inset-0 opacity-20 "
        style={{
          backgroundImage: `
            linear-gradient(to right, hsl(var(--border)) 1px, transparent 1px),
            linear-gradient(to bottom, hsl(var(--border)) 1px, transparent 1px)
          `,
          backgroundSize: "64px 64px",
        }}
      />

      {/* Gradient Blob */}
      <div className="absolute left-1/2 top-40 h-130 w-130 -translate-x-1/2 rounded-full bg-primary/15 blur-[120px]" />

      <div className="relative z-10 my-10 grid place-items-center">
        {children}
      </div>
    </main>
  );
}
