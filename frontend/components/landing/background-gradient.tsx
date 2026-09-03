"use client";

import { motion } from "motion/react";

export default function BackgroundGradient() {
  return (
    <>
      <div className="absolute inset-0 -z-10 ">
        <motion.div
          animate={{
            x: [-80, 80, -80],
            y: [-40, 40, -40],
            scale: [1, 1.1, 1],
          }}
          transition={{
            duration: 18,
            repeat: Infinity,
            ease: "easeInOut",
          }}
          className="absolute left-1/2 top-24 h-137.5 w-137.5 -translate-x-1/2 rounded-full bg-primary/15 blur-[120px]"
        />

        <motion.div
          animate={{
            x: [60, -60, 60],
            y: [40, -30, 40],
          }}
          transition={{
            duration: 22,
            repeat: Infinity,
            ease: "easeInOut",
          }}
          className="absolute right-20 top-40 h-75 w-75 rounded-full bg-accent/15 blur-[100px]"
        />
      </div>
    </>
  );
}
