import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        border: "oklch(var(--border) / <alpha-value>)",
        canvas: "oklch(var(--canvas) / <alpha-value>)",
        panel: "oklch(var(--panel) / <alpha-value>)",
        ink: "oklch(var(--ink) / <alpha-value>)",
        muted: "oklch(var(--muted) / <alpha-value>)",
        brand: "oklch(var(--brand) / <alpha-value>)",
        accent: "oklch(var(--accent) / <alpha-value>)",
        danger: "oklch(var(--danger) / <alpha-value>)"
      }
    }
  },
  plugins: []
};

export default config;

