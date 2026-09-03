import BackgroundGradient from "@/components/landing/background-gradient";
import CTA from "@/components/landing/cta";
import FeatureGrid from "@/components/landing/feature-grid";
import Footer from "@/components/landing/footer";
import Hero from "@/components/landing/hero";
import Navbar from "@/components/landing/Navbar";
import PromptDemo from "@/components/landing/prompt-demo";
import Workflow from "@/components/landing/workflow";

import Image from "next/image";

export default function Home() {
  return (
    <>
      <BackgroundGradient />
      <Navbar />
      <Hero />
      <PromptDemo />
      <FeatureGrid />
      <Workflow />
      <CTA />
      <Footer />
    </>
  );
}
