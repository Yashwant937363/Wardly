"use client";

import { motion } from "motion/react";
import {
  ArrowDown,
  Camera,
  Brain,
  MessageSquare,
  Sparkles,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

const steps = [
  {
    icon: Camera,
    title: "Build Your Digital Wardrobe",
    description:
      "Upload photos of your clothes. Wardly automatically identifies categories, colors, materials, and other details using AI.",
  },
  {
    icon: Brain,
    title: "Wardly Understands Everything",
    description:
      "Every clothing item becomes searchable and connected. Wardly remembers your wardrobe and understands how pieces work together.",
  },
  {
    icon: MessageSquare,
    title: "Talk Naturally",
    description:
      "Ask questions like you would to a personal stylist. No filters or complicated forms—just natural conversation.",
  },
  {
    icon: Sparkles,
    title: "Get Personalized Recommendations",
    description:
      "Receive outfit ideas, packing lists, shopping suggestions, and style advice tailored to your wardrobe and plans.",
  },
];

export default function Workflow() {
  return (
    <section id="workflow" className="container py-28">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="mx-auto max-w-3xl text-center"
      >
        <Badge variant="secondary">How It Works</Badge>

        <h2 className="mt-5 text-4xl font-bold tracking-tight">
          Four simple steps to your next outfit
        </h2>

        <p className="mt-4 text-lg text-muted-foreground">
          Wardly learns your wardrobe once, then helps you whenever you need
          styling advice.
        </p>
      </motion.div>

      <div className="mx-auto mt-20 flex max-w-5xl flex-col gap-6">
        {steps.map((step, index) => {
          const Icon = step.icon;

          return (
            <motion.div
              key={step.title}
              initial={{ opacity: 0, y: 40 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{
                delay: index * 0.12,
              }}
            >
              <Card className="p-6">
                <div className="flex flex-col gap-6 md:flex-row md:items-center">
                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl border">
                    <Icon className="h-7 w-7" />
                  </div>

                  <div className="flex-1">
                    <div className="flex items-center gap-3">
                      <Badge variant="outline">Step {index + 1}</Badge>

                      <h3 className="text-xl font-semibold">{step.title}</h3>
                    </div>

                    <p className="mt-3 leading-7 text-muted-foreground">
                      {step.description}
                    </p>
                  </div>
                </div>
              </Card>

              {index !== steps.length - 1 && (
                <div className="flex justify-center py-4">
                  <ArrowDown className="h-5 w-5 text-muted-foreground" />
                </div>
              )}
            </motion.div>
          );
        })}
      </div>
    </section>
  );
}
