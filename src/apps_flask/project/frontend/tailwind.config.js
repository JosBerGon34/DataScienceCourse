/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      colors: {
        // slate scale is built into Tailwind; here we add semantic ramps
        success: { DEFAULT: "#22c55e", muted: "#14532d" },
        danger: { DEFAULT: "#ef4444", muted: "#7f1d1d" },
      },
      boxShadow: {
        card: "0 1px 3px rgba(0,0,0,0.12), 0 4px 14px rgba(0,0,0,0.06)",
      },
    },
  },
  plugins: [],
};
