"use client";

import { motion } from "motion/react";
import { Bot, CheckCircle2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";

import {
  Briefcase,
  CloudSun,
  MapPinned,
  Shirt,
  ShoppingBag,
  Sparkles,
  Plane,
  CalendarHeart,
} from "lucide-react";
import { useEffect, useState } from "react";

export const demos = [
  {
    id: 1,

    prompt:
      "I'm going to Goa for 5 days. Help me decide what to wear and what I should pack.",

    title: "Goa Trip",

    thinking: [
      {
        icon: Plane,
        text: "Understanding your trip",
      },
      {
        icon: CloudSun,
        text: "Checking Goa weather",
      },
      {
        icon: Shirt,
        text: "Searching your wardrobe",
      },
      {
        icon: Sparkles,
        text: "Matching outfit colors",
      },
    ],

    result: {
      title: "Trip Ready ✨",
      summary:
        "Created 6 outfit combinations and a complete packing checklist.",

      bullets: [
        "6 outfit combinations",
        "Packing checklist prepared",
        "Weather considered",
        "Missing sunglasses detected",
      ],
    },
  },

  {
    id: 2,

    title: "Wedding",

    prompt:
      "I'm attending my friend's wedding this weekend. Style me with clothes already in my wardrobe.",

    thinking: [
      {
        icon: CalendarHeart,
        text: "Understanding the occasion",
      },
      {
        icon: Shirt,
        text: "Finding formal outfits",
      },
      {
        icon: Sparkles,
        text: "Matching colors",
      },
      {
        icon: ShoppingBag,
        text: "Checking missing accessories",
      },
    ],

    result: {
      title: "Wedding Ready 💍",
      summary: "Found elegant combinations using your existing wardrobe.",

      bullets: [
        "3 formal outfit ideas",
        "Recommended brown loafers",
        "Matching watch selected",
        "Suggested pocket square",
      ],
    },
  },

  {
    id: 3,

    title: "Interview",

    prompt:
      "I have a software engineering interview tomorrow. What should I wear?",

    thinking: [
      {
        icon: Briefcase,
        text: "Understanding dress code",
      },
      {
        icon: Shirt,
        text: "Searching business casual clothing",
      },
      {
        icon: Sparkles,
        text: "Balancing professionalism",
      },
      {
        icon: ShoppingBag,
        text: "Preparing final outfit",
      },
    ],

    result: {
      title: "Interview Ready 💼",
      summary: "Prepared a professional outfit suitable for interviews.",

      bullets: [
        "White Oxford shirt",
        "Navy chinos",
        "White sneakers",
        "Minimal accessories",
      ],
    },
  },

  {
    id: 4,

    title: "Date Night",

    prompt:
      "I'm going on a dinner date tonight. Suggest something stylish but not overdressed.",

    thinking: [
      {
        icon: Shirt,
        text: "Finding smart casual clothes",
      },
      {
        icon: Sparkles,
        text: "Matching complementary colors",
      },
      {
        icon: ShoppingBag,
        text: "Selecting accessories",
      },
      {
        icon: CloudSun,
        text: "Checking evening weather",
      },
    ],

    result: {
      title: "Date Night Ready ❤️",
      summary: "Created stylish combinations for a relaxed evening.",

      bullets: [
        "4 outfit suggestions",
        "Layer recommendation",
        "Sneaker option",
        "Light jacket suggested",
      ],
    },
  },

  {
    id: 5,

    title: "College",

    prompt:
      "I have classes all day tomorrow. I want something comfortable and stylish.",

    thinking: [
      {
        icon: Shirt,
        text: "Searching casual clothes",
      },
      {
        icon: Sparkles,
        text: "Matching colors",
      },
      {
        icon: CloudSun,
        text: "Checking weather",
      },
      {
        icon: ShoppingBag,
        text: "Preparing recommendations",
      },
    ],

    result: {
      title: "College Ready 🎒",
      summary: "Found comfortable outfits perfect for a long day on campus.",

      bullets: [
        "5 casual outfits",
        "Comfort-first styling",
        "Light backpack suggested",
        "Rain jacket recommended",
      ],
    },
  },
];

const thinking = [
  "Understanding your request",
  "Checking Goa weather",
  "Searching your wardrobe",
  "Matching colors",
  "Building outfits",
];

export default function PromptDemo() {
  const [current, setCurrent] = useState(0);

  const demo = demos[current];
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrent((prev) => (prev + 1) % demos.length);
    }, 6000);

    return () => clearInterval(interval);
  }, []);
  return (
    <section className="container py-28">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="mx-auto mb-16 max-w-3xl text-center"
      >
        <Badge variant="secondary">AI Conversation</Badge>

        <h2 className="mt-5 text-4xl font-bold">Talk to Wardly naturally</h2>

        <p className="mt-4 text-lg text-muted-foreground">
          No filters. No forms. Just tell Wardly what you're planning, and it
          figures out the rest.
        </p>
      </motion.div>

      <Card className="mx-auto max-w-5xl overflow-hidden">
        {/* User */}

        <div className="p-8">
          <p className="font-semibold">You</p>

          <div className="mt-4 rounded-xl border bg-muted/40 p-5">
            {demo.prompt}
          </div>
        </div>

        <Separator />

        {/* AI */}

        <div className="p-8">
          <div className="flex items-center gap-3">
            <div className="rounded-full bg-primary p-2 text-primary-foreground">
              <Bot className="h-5 w-5" />
            </div>

            <div>
              <p className="font-semibold">Wardly</p>

              <p className="text-sm text-muted-foreground">AI Fashion Agent</p>
            </div>
          </div>

          <div className="mt-8 space-y-4">
            {demo.thinking.map((item, index) => {
              const Icon = item.icon;

              return (
                <motion.div
                  key={demo.id + index}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.35 }}
                  className="flex items-center gap-3"
                >
                  <CheckCircle2 className="h-5 w-5 text-primary" />

                  <Icon className="h-5 w-5 text-muted-foreground" />

                  <span>{item.text}</span>
                </motion.div>
              );
            })}
          </div>

          <motion.div
            initial={{
              opacity: 0,
              y: 12,
            }}
            whileInView={{
              opacity: 1,
              y: 0,
            }}
            transition={{
              delay: 0.9,
            }}
            viewport={{ once: true }}
            className="mt-10 rounded-xl border bg-muted/40 p-6"
          >
            <div className="mb-4 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />

              <p className="font-medium">Recommendation Ready</p>
            </div>

            <ul className="space-y-3">
              {demo.result.bullets.map((bullet) => (
                <li
                  key={bullet}
                  className="flex items-center gap-2 text-muted-foreground"
                >
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  <span>{bullet}</span>
                </li>
              ))}
            </ul>
          </motion.div>
        </div>
      </Card>
    </section>
  );
}
