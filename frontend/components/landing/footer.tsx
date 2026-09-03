"use client";

import Link from "next/link";
import { Sparkles } from "lucide-react";

const product = [
  {
    label: "Features",
    href: "#features",
  },
  {
    label: "How it Works",
    href: "#workflow",
  },
  {
    label: "Roadmap",
    href: "#roadmap",
  },
  {
    label: "Pricing",
    href: "#pricing",
  },
];

const company = [
  {
    label: "About",
    href: "#",
  },
  {
    label: "Contact",
    href: "#",
  },
  {
    label: "Privacy",
    href: "#",
  },
  {
    label: "Terms",
    href: "#",
  },
];

export default function Footer() {
  return (
    <footer className="border-t">
      <div className="container py-16">
        <div className="grid gap-12 md:grid-cols-[2fr_1fr_1fr]">
          {/* Brand */}

          <div>
            <Link href="/" className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground">
                <Sparkles className="h-5 w-5" />
              </div>

              <div>
                <p className="font-semibold">Wardly</p>

                <p className="text-sm text-muted-foreground">
                  AI Fashion Agent
                </p>
              </div>
            </Link>

            <p className="mt-6 max-w-sm leading-7 text-muted-foreground">
              Wardly helps you organize your wardrobe, discover new outfit
              combinations, and receive personalized style recommendations
              through AI.
            </p>
          </div>

          {/* Product */}

          <div>
            <h3 className="font-semibold">Product</h3>

            <div className="mt-5 flex flex-col gap-3">
              {product.map((item) => (
                <Link
                  key={item.label}
                  href={item.href}
                  className="text-muted-foreground transition-colors hover:text-foreground"
                >
                  {item.label}
                </Link>
              ))}
            </div>
          </div>

          {/* Company */}

          <div>
            <h3 className="font-semibold">Company</h3>

            <div className="mt-5 flex flex-col gap-3">
              {company.map((item) => (
                <Link
                  key={item.label}
                  href={item.href}
                  className="text-muted-foreground transition-colors hover:text-foreground"
                >
                  {item.label}
                </Link>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-16 flex flex-col items-center justify-between gap-4 border-t pt-8 text-sm text-muted-foreground md:flex-row">
          <p>© {new Date().getFullYear()} Wardly. All rights reserved.</p>

          <div className="flex items-center gap-6">
            <Link href="#" className="hover:text-foreground">
              GitHub
            </Link>

            <Link href="#" className="hover:text-foreground">
              X
            </Link>

            <Link href="#" className="hover:text-foreground">
              LinkedIn
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
