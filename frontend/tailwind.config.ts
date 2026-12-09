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
