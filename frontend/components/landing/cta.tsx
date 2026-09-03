"use client";

import { motion } from "motion/react";
import { ArrowRight, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export default function CTA() {
  return (
    <section className="container py-28">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.5 }}
      >
        <Card className="overflow-hidden p-10 md:p-16">
          <div className="mx-auto flex max-w-3xl flex-col items-center text-center">
            <Badge variant="secondary" className="gap-2">
              <Sparkles className="h-3.5 w-3.5" />
              AI Fashion Agent
            </Badge>

            <h2 className="mt-6 text-4xl font-bold tracking-tight md:text-5xl">
              Your wardrobe already has
              <span className="block text-primary">great outfits.</span>
            </h2>

            <p className="mt-6 text-lg leading-8 text-muted-foreground">
              Stop wondering what to wear. Let Wardly organize your wardrobe,
              understand your style, and recommend outfits tailored to every
              occasion.
            </p>

            <div className="mt-10 flex flex-wrap justify-center gap-4">
              <Button size="lg">
                Start Your Wardrobe
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>

              <Button size="lg" variant="outline">
                Watch Demo
              </Button>
            </div>

            <p className="mt-8 text-sm text-muted-foreground">
              Free to get started • No credit card required
            </p>
          </div>
        </Card>
      </motion.div>
    </section>
  );
}
