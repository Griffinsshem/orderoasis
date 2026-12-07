"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ExternalLink, Globe, Code2, Mail, MapPin, Phone } from "lucide-react";

const NAV = {
  Explore: [
    { label: "Restaurants", href: "/restaurants" },
    { label: "Cuisines", href: "/restaurants" },
    { label: "Popular Now", href: "/restaurants?sort=popular" },
    { label: "New Arrivals", href: "/restaurants?sort=newest" },
  ],
  Account: [
    { label: "Sign In", href: "/auth/login" },
    { label: "Register", href: "/auth/register" },
    { label: "My Orders", href: "/orders" },
    { label: "Settings", href: "/account/settings" },
  ],
  Company: [
    { label: "About", href: "/about" },
    { label: "Careers", href: "/careers" },
    { label: "Partner With Us", href: "/partner" },
    { label: "Blog", href: "/blog" },
  ],
  Legal: [
    { label: "Privacy Policy", href: "/legal/privacy" },
    { label: "Terms of Service", href: "/legal/terms" },
    { label: "Cookie Policy", href: "/legal/cookies" },
  ],
};

const SOCIAL = [
  { icon: Code2, href: "#", label: "GitHub" },
  { icon: Globe, href: "#", label: "Website" },
  { icon: ExternalLink, href: "#", label: "LinkedIn" },
];

export function Footer() {
  return (
    <footer className="border-t border-white/5 bg-obsidian-950/80 backdrop-blur-sm">
      <div className="max-w-7xl mx-auto px-6 pt-16 pb-10">
        {/* Top row */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-10 mb-12">
          {/* Brand col */}
          <div className="md:col-span-2 space-y-4">
            <Link href="/" className="inline-flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg glass-gold flex items-center justify-center">
                <span className="font-display font-black text-gold-400 text-sm">O</span>
              </div>
              <span className="font-display font-bold text-lg">
                Order<span className="text-gradient-gold">Oasis</span>
              </span>
            </Link>
            <p className="text-white/40 text-sm leading-relaxed max-w-xs">
              Nairobi&rsquo;s premium food delivery platform. Restaurant-quality meals,
              delivered with care.
            </p>

            {/* Contact */}
            <div className="space-y-2 pt-2">
              {[
                { icon: MapPin, text: "Westlands, Nairobi, Kenya" },
                { icon: Phone, text: "+254 700 000 000" },
                { icon: Mail, text: "hello@orderoasis.co.ke" },
              ].map(({ icon: Icon, text }) => (
                <div key={text} className="flex items-center gap-2 text-white/35 text-xs">
                  <Icon size={12} className="text-gold-500/60 shrink-0" />
                  <span>{text}</span>
                </div>
              ))}
            </div>

            {/* Socials */}
            <div className="flex items-center gap-3 pt-2">
              {SOCIAL.map(({ icon: Icon, href, label }) => (
                <motion.a
                  key={label}
                  href={href}
                  aria-label={label}
                  whileHover={{ y: -2 }}
                  className="w-8 h-8 rounded-lg glass flex items-center justify-center text-white/40 hover:text-gold-400 transition-colors"
                >
                  <Icon size={14} />
                </motion.a>
              ))}
            </div>
          </div>

          {/* Nav cols */}
          {Object.entries(NAV).map(([group, links]) => (
            <div key={group}>
              <p className="text-xs font-semibold text-white/50 uppercase tracking-widest mb-4">
                {group}
              </p>
              <ul className="space-y-2.5">
                {links.map(({ label, href }) => (
                  <li key={label}>
                    <Link
                      href={href}
                      className="text-sm text-white/35 hover:text-gold-400 transition-colors"
                    >
                      {label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Bottom bar */}
        <div className="border-t border-white/5 pt-6 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-white/25 text-xs">
            &copy; {new Date().getFullYear()} OrderOasis. All rights reserved.
          </p>
          <div className="flex items-center gap-1 text-white/20 text-xs">
            <span>Made with</span>
            <span className="text-gold-500/60">♦</span>
            <span>in Nairobi</span>
          </div>
        </div>
      </div>
    </footer>
  );
}
