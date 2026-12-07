import { HeroSection } from "@/components/home/hero-section";
import { FeaturedRestaurants } from "@/components/home/featured-restaurants";
import { HowItWorks } from "@/components/home/how-it-works";
import { StatsBar } from "@/components/home/stats-bar";
import { Footer } from "@/components/layout/footer";

export default function HomePage() {
  return (
    <div className="relative">
      <HeroSection />
      <StatsBar />
      <FeaturedRestaurants />
      <HowItWorks />
      <Footer />
    </div>
  );
}
