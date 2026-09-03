"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Menu, Sparkles, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/src/lib/utils";
import { useRouter } from "next/navigation";

const navigation = [
  {
    name: "Features",
    href: "#features",
  },
  {
    name: "How it Works",
    href: "#workflow",
  },
  {
    name: "Roadmap",
    href: "#roadmap",
  },
  {
    name: "Pricing",
    href: "#pricing",
  },
];

export default function Navbar() {
  const [isScrolled, setIsScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const router = useRouter();
  useEffect(() => {
    const onScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };

    onScroll();

    window.addEventListener("scroll", onScroll);

    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleLoginClick = () => {
    router.push("/login");
  };

  return (
    <>
      <motion.header
        initial={{ y: -40, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{
          duration: 0.3,
        }}
        className={cn(
          "fixed inset-x-0 top-0 z-50 transition-all duration-300",
          isScrolled &&
            "border-b bg-background/80 backdrop-blur-xl supports-backdrop-filter:bg-background/70",
        )}
      >
        <div className="container mx-auto flex h-16 items-center justify-between px-5 lg:px-8">
          {/* Logo */}

          <Link href="/" className="flex items-center gap-2">
            <div className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
              <Sparkles className="size-5" />
            </div>

            <div className="flex flex-col leading-none">
              <span className="text-lg font-semibold tracking-tight">
                Wardly
              </span>

              <span className="text-xs text-muted-foreground">
                AI Fashion Agent
              </span>
            </div>
          </Link>

          {/* Desktop */}

          <nav className="hidden items-center gap-8 md:flex">
            {navigation.map((item) => (
              <Link
                key={item.name}
                href={item.href}
                className="text-sm text-muted-foreground transition-colors hover:text-foreground"
              >
                {item.name}
              </Link>
            ))}
          </nav>

          {/* Right */}

          <div className="hidden items-center gap-3 md:flex">
            <Button variant="ghost" size="sm" onClick={handleLoginClick}>
              Sign In
            </Button>

            <Button size="sm">Get Started</Button>
          </div>

          {/* Mobile */}

          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setOpen(!open)}
          >
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </Button>
        </div>
      </motion.header>

      {/* Mobile Drawer */}

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{
              opacity: 0,
              y: -20,
            }}
            animate={{
              opacity: 1,
              y: 0,
            }}
            exit={{
              opacity: 0,
              y: -20,
            }}
            transition={{
              duration: 0.2,
            }}
            className="fixed inset-x-4 top-20 z-40 rounded-2xl border bg-background p-6 shadow-xl md:hidden"
          >
            <div className="flex flex-col gap-6">
              {navigation.map((item) => (
                <Link
                  key={item.name}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className="text-sm text-muted-foreground transition-colors hover:text-foreground"
                >
                  {item.name}
                </Link>
              ))}

              <Button variant="outline" onClick={handleLoginClick}>
                Sign In
              </Button>

              <Button>Get Started</Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
