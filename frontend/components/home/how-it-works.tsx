import { Search, ShoppingCart, Truck, CheckCircle } from "lucide-react";
import Link from "next/link";

const STEPS = [
  {
    icon: Search,
    title: "Discover",
    description:
      "Browse Nairobi's finest restaurants. Filter by cuisine, rating, or delivery time.",
    number: "01",
  },
  {
    icon: ShoppingCart,
    title: "Order",
    description:
      "Add your favourites to cart. Customise, choose delivery address, and checkout securely.",
    number: "02",
  },
  {
    icon: Truck,
    title: "Track",
    description:
      "Watch your order in real-time — from kitchen confirmation to your doorstep.",
    number: "03",
  },
  {
    icon: CheckCircle,
    title: "Enjoy",
    description:
      "Savour restaurant-quality food in the comfort of your home. Leave a review.",
    number: "04",
  },
];

export function HowItWorks() {
  return (
    <section className="py-28 px-6 relative overflow-hidden">
      <div className="max-w-5xl mx-auto relative">
        {/* Header */}
        <div className="text-center mb-16">
          <p className="text-gold-500 text-[11px] font-semibold tracking-[0.18em] uppercase mb-3">
            Simple &amp; Seamless
          </p>
          <h2 className="font-display font-bold text-4xl sm:text-5xl mb-4">
            How It Works
          </h2>
          <p className="text-white/40 text-base max-w-sm mx-auto">
            From discovery to your doorstep in four effortless steps.
          </p>
        </div>

        {/* Steps */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {STEPS.map((step) => (
            <div key={step.number} className="card-glass p-7 text-center">
              <p className="font-mono text-[11px] font-bold tracking-widest text-gold-500/70 mb-4">
                {step.number}
              </p>

              <div className="w-14 h-14 rounded-2xl glass-gold flex items-center justify-center mx-auto mb-5">
                <step.icon size={22} className="text-gold-400" />
              </div>

              <h3 className="font-display font-semibold text-lg mb-2">
                {step.title}
              </h3>
              <p className="text-white/40 text-sm leading-relaxed">
                {step.description}
              </p>
            </div>
          ))}
        </div>

        {/* Bottom CTA */}
        <div className="text-center mt-14">
          <Link href="/restaurants" className="btn-gold">
            Get Started — It&apos;s Free
          </Link>
        </div>
      </div>
    </section>
  );
}
