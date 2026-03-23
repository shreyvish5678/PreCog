import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Space Grotesk"', "sans-serif"],
        mono: ['"IBM Plex Mono"', "monospace"],
        sans: ["Sora", "sans-serif"],
        serif: ['"Instrument Serif"', "serif"],
      },
      colors: {
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        card: "hsl(var(--card))",
        "card-foreground": "hsl(var(--card-foreground))",
        border: "hsl(var(--border))",
        muted: "hsl(var(--muted))",
        "muted-foreground": "hsl(var(--muted-foreground))",
        primary: "hsl(var(--primary))",
        "primary-foreground": "hsl(var(--primary-foreground))",
        accent: "hsl(var(--accent))",
        "accent-foreground": "hsl(var(--accent-foreground))",
        secondary: "hsl(var(--secondary))",
        "secondary-foreground": "hsl(var(--secondary-foreground))",
        destructive: "hsl(var(--destructive))",
        surface: "hsl(var(--surface))",
        glow: "hsl(var(--glow))",
        "surface-elevated": "hsl(var(--surface-elevated))",
        "text-bright": "hsl(var(--text-bright))",
        "text-dim": "hsl(var(--text-dim))",
      },
      boxShadow: {
        panel: "0 30px 90px -40px rgba(0, 0, 0, 0.82)",
      },
      borderRadius: {
        xl2: "1.5rem",
      },
      keyframes: {
        "pulse-dim": {
          "0%, 100%": { opacity: "0.3" },
          "50%": { opacity: "0.82" },
        },
        "signal-travel": {
          "0%": { backgroundPosition: "200% 0" },
          "100%": { backgroundPosition: "-40% 0" },
        },
      },
      animation: {
        "pulse-dim": "pulse-dim 2s ease-in-out infinite",
        "signal-travel": "signal-travel 5.6s linear infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
