import Navbar from "@/components/Navbar";
import { AgentsSection } from "@/components/landing/AgentsSection";
import { ArchitectureSection } from "@/components/landing/ArchitectureSection";
import { FeatureGrid } from "@/components/landing/FeatureGrid";
import { FooterSection } from "@/components/landing/FooterSection";
import { HeroSection } from "@/components/landing/HeroSection";
import { PipelineSection } from "@/components/landing/PipelineSection";
import { ScenarioStrip } from "@/components/landing/ScenarioStrip";
import { SimulationSection } from "@/components/landing/SimulationSection";

export default function IndexPage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar />
      <main>
        <HeroSection />
        <FeatureGrid />
        <ScenarioStrip />
        <PipelineSection />
        <AgentsSection />
        <ArchitectureSection />
        <SimulationSection />
      </main>
      <FooterSection />
    </div>
  );
}
