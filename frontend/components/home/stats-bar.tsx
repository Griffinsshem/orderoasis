import { UtensilsCrossed, Users, Clock, MapPin } from "lucide-react";

const STATS = [
  { icon: UtensilsCrossed, value: "200+", label: "Partner Restaurants",   suffix: "" },
  { icon: Users,           value: "50K+", label: "Happy Customers",        suffix: "" },
  { icon: Clock,           value: "28",   label: "Min Avg Delivery",       suffix: " min" },
  { icon: MapPin,          value: "15",   label: "Nairobi Neighbourhoods", suffix: "" },
];

export function StatsBar() {
  return (
    <section className="relative py-16 overflow-hidden">
      {/* Top & bottom separator lines */}
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-gold-500/20 to-transparent" />
      <div className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-gold-500/20 to-transparent" />

      <div className="relative max-w-5xl mx-auto px-6 grid grid-cols-2 lg:grid-cols-4 gap-8 lg:gap-12">
        {STATS.map((stat) => (
          <div
            key={stat.label}
            className="flex flex-col items-center text-center gap-4"
          >
            <div className="w-11 h-11 rounded-2xl glass-gold flex items-center justify-center shrink-0">
              <stat.icon size={18} className="text-gold-400" />
            </div>

            <div>
              <p className="font-display font-black text-3xl sm:text-4xl text-white leading-none">
                {stat.value}
                {stat.suffix && (
                  <span className="text-xl text-gold-400 ml-0.5">{stat.suffix}</span>
                )}
              </p>
              <p className="text-white/35 text-xs font-medium mt-1.5 tracking-wide">
                {stat.label}
              </p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
