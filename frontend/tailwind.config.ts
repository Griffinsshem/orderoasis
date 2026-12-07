import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Deep cinematic blacks
        obsidian: {
          950: "#04040a",
          900: "#080810",
          850: "#0c0c18",
          800: "#101020",
          700: "#181830",
          600: "#1e1e3c",
        },
        // Gold / amber accent system
        gold: {
          50:  "#fffbeb",
          100: "#fef3c7",
          200: "#fde68a",
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",
          600: "#d97706",
          700: "#b45309",
          800: "#92400e",
          900: "#78350f",
        },
        amber: {
          glow: "#f59e0b",
          warm: "#fbbf24",
          rich: "#d97706",
        },
        // Glass / muted tones
        glass: {
          white:  "rgba(255,255,255,0.05)",
          gold:   "rgba(245,158,11,0.08)",
          border: "rgba(255,255,255,0.08)",
          hover:  "rgba(255,255,255,0.12)",
        },
      },
      backgroundImage: {
        // Cinematic gradients
        "hero-radial":
          "radial-gradient(ellipse 80% 60% at 50% 0%, rgba(245,158,11,0.15) 0%, rgba(4,4,10,0) 70%)",
        "gold-shimmer":
          "linear-gradient(135deg, #f59e0b 0%, #fbbf24 50%, #d97706 100%)",
        "card-glass":
          "linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.02) 100%)",
        "nav-glass":
          "linear-gradient(to bottom, rgba(4,4,10,0.95) 0%, rgba(4,4,10,0.85) 100%)",
      },
      boxShadow: {
        "gold-sm":   "0 0 12px rgba(245,158,11,0.3)",
        "gold-md":   "0 0 24px rgba(245,158,11,0.4)",
        "gold-lg":   "0 0 48px rgba(245,158,11,0.3)",
        "gold-glow": "0 0 80px rgba(245,158,11,0.15)",
        "card-glass":"0 4px 24px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.08)",
        "card-hover":"0 8px 40px rgba(0,0,0,0.6), 0 0 24px rgba(245,158,11,0.15), inset 0 1px 0 rgba(255,255,255,0.1)",
      },
      fontFamily: {
        display: ["var(--font-display)", "serif"],
        body:    ["var(--font-body)", "sans-serif"],
        mono:    ["var(--font-mono)", "monospace"],
      },
      animation: {
        "fade-up":        "fadeUp 0.6s ease forwards",
        "fade-in":        "fadeIn 0.4s ease forwards",
        "slide-right":    "slideRight 0.5s ease forwards",
        "shimmer":        "shimmer 2.5s linear infinite",
        "pulse-gold":     "pulseGold 2s ease-in-out infinite",
        "float":          "float 6s ease-in-out infinite",
        "spin-slow":      "spin 8s linear infinite",
        "grain":          "grain 0.5s steps(1) infinite",
      },
      keyframes: {
        fadeUp: {
          "0%":   { opacity: "0", transform: "translateY(24px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        fadeIn: {
          "0%":   { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideRight: {
          "0%":   { opacity: "0", transform: "translateX(-24px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        shimmer: {
          "0%":   { backgroundPosition: "-200% center" },
          "100%": { backgroundPosition: "200% center" },
        },
        pulseGold: {
          "0%, 100%": { boxShadow: "0 0 12px rgba(245,158,11,0.3)" },
          "50%":      { boxShadow: "0 0 32px rgba(245,158,11,0.6)" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0)" },
          "50%":      { transform: "translateY(-12px)" },
        },
        grain: {
          "0%, 100%": { transform: "translate(0, 0)" },
          "10%":      { transform: "translate(-2%, -3%)" },
          "20%":      { transform: "translate(3%, 2%)" },
          "30%":      { transform: "translate(-1%, 4%)" },
          "40%":      { transform: "translate(2%, -2%)" },
          "50%":      { transform: "translate(-3%, 1%)" },
          "60%":      { transform: "translate(1%, 3%)" },
          "70%":      { transform: "translate(-2%, -1%)" },
          "80%":      { transform: "translate(3%, -3%)" },
          "90%":      { transform: "translate(-1%, 2%)" },
        },
      },
      backdropBlur: {
        xs: "2px",
      },
      transitionTimingFunction: {
        "in-expo":  "cubic-bezier(0.95, 0.05, 0.795, 0.035)",
        "out-expo": "cubic-bezier(0.19, 1, 0.22, 1)",
        spring:     "cubic-bezier(0.34, 1.56, 0.64, 1)",
      },
    },
  },
  plugins: [],
};

export default config;
