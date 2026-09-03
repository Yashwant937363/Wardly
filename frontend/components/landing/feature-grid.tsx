"use client";

import { motion } from "motion/react";
import {
  ArrowUpRight,
  Bot,
  CalendarDays,
  CheckCircle2,
  Clock3,
  Mic,
  Search,
  Shirt,
  ShoppingBag,
  Sparkles,
  BriefcaseBusiness,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

const availableFeatures = [
  {
    icon: Bot,
    title: "AI Fashion Agent",
    description:
      "Talk naturally with Wardly and receive personalized outfit recommendations.",
  },
  {
    icon: Shirt,
    title: "Digital Wardrobe",
    description: "Organize every clothing item with AI-powered understanding.",
  },
  {
    icon: Search,
    title: "Natural Search",
    description:
      "Search your wardrobe using everyday language instead of filters.",
  },
  {
    icon: Sparkles,
    title: "Outfit Recommendations",
    description:
      "Generate outfit combinations based on your wardrobe and occasion.",
  },
];

const upcomingFeatures = [
  {
    icon: ShoppingBag,
    title: "Shopping Agent",
  },
  {
    icon: BriefcaseBusiness,
    title: "Travel Packing",
  },
  {
    icon: CalendarDays,
    title: "Calendar Planning",
  },
  {
    icon: Mic,
    title: "Voice Assistant",
  },
];

export default function FeatureGrid() {
  return (
    <section id="features" className="container py-28">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="mx-auto max-w-3xl text-center"
      >
        <Badge variant="secondary">Features</Badge>

        <h2 className="mt-5 text-4xl font-bold tracking-tight">
          Everything your AI stylist can do
        </h2>

        <p className="mt-4 text-lg text-muted-foreground">
          Wardly is evolving into a complete AI fashion companion. Here's what
          you can expect.
        </p>
      </motion.div>

      {/* Available */}

      <div className="mt-16">
        <div className="mb-6 flex items-center gap-3">
          <CheckCircle2 className="h-5 w-5 text-primary" />
          <h3 className="text-xl font-semibold">Available Today</h3>
        </div>

        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {availableFeatures.map((feature, index) => {
            const Icon = feature.icon;

            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 25 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{
                  delay: index * 0.08,
                }}
                viewport={{ once: true }}
              >
                <Card className="group h-full p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-lg">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg border">
                    <Icon className="h-6 w-6" />
                  </div>

                  <h4 className="mt-6 font-semibold">{feature.title}</h4>

                  <p className="mt-3 text-sm leading-6 text-muted-foreground">
                    {feature.description}
                  </p>

                  <div className="mt-6 flex items-center gap-2 text-sm font-medium text-primary opacity-0 transition-opacity group-hover:opacity-100">
                    Learn more
                    <ArrowUpRight className="h-4 w-4" />
                  </div>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Upcoming */}

      <div className="mt-20">
        <div className="mb-6 flex items-center gap-3">
          <Clock3 className="h-5 w-5 text-primary" />
          <h3 className="text-xl font-semibold">Coming Soon</h3>
        </div>

        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {upcomingFeatures.map((feature, index) => {
            const Icon = feature.icon;

            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 25 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{
                  delay: index * 0.08,
                }}
                viewport={{ once: true }}
              >
                <Card className="h-full border-dashed p-6">
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg border">
                    <Icon className="h-6 w-6 text-muted-foreground" />
                  </div>

                  <h4 className="mt-6 font-semibold">{feature.title}</h4>

                  <Badge variant="outline" className="mt-4">
                    Coming Soon
                  </Badge>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
