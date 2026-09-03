"use client";

import { motion } from "motion/react";
import { ArrowRight, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export default function Hero() {
  return (
    <div className="container flex min-h-[85vh] flex-col items-center justify-center px-6 mt-16 text-center">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
      >
        <motion.div
          initial={{ opacity: 0, y: -15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{
            duration: 0.6,
          }}
        >
          <Badge>AI Fashion Agent</Badge>
        </motion.div>

        <h1 className="mx-auto max-w-5xl text-5xl font-bold tracking-tight md:text-7xl">
          Meet your
          <span className="block text-primary">AI Fashion Agent</span>
        </h1>

        <p className="mx-auto mt-8 max-w-2xl text-lg leading-8 text-muted-foreground">
          Organize your wardrobe, create outfits, plan trips, and receive
          personalized style advice through one conversation.
        </p>

        <div className="mt-10 flex flex-wrap justify-center gap-4">
          <Button size="lg">
            Get Started
            <ArrowRight className="ml-2 h-4 w-4" />
          </Button>

          <Button variant="outline" size="lg">
            Watch Demo
          </Button>
        </div>

        <p className="mt-12 text-sm text-muted-foreground">
          AI Stylist • Outfit Planner • Packing Assistant • Coming Soon
        </p>
      </motion.div>
    </div>
  );
}
