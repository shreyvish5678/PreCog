import { motion } from "framer-motion";

import { Navbar } from "@/components/Navbar";
import { FeatureGrid } from "@/components/landing/FeatureGrid";
import { HeroSection } from "@/components/landing/HeroSection";
import { ScenarioStrip } from "@/components/landing/ScenarioStrip";

const fade = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, amount: 0.2 },
  transition: { duration: 0.7, ease: [0.22, 1, 0.36, 1] },
};

export default function IndexPage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar />
      <main>
        <HeroSection />
        <motion.div {...fade}>
          <FeatureGrid />
        </motion.div>
        <motion.div {...fade}>
          <ScenarioStrip />
        </motion.div>
      </main>
    </div>
  );
}
