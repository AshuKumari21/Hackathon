/** @type {import('tailwindcss').Config} */
// SwasthyaSaaS design tokens — calm, light healthcare theme.
// One brand colour (deep green-teal). Status colours are reserved for health meaning only:
// ok = normal, attn = needs attention, crit = urgent / emergency.
// Tailwind's default slate/teal palettes are left untouched (no remapping).
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        page: "#F7F9FB",
        line: "#E3E8EF",
        ink: "#0F1D2C",
        muted: "#5B6B7F",
        brand: { DEFAULT: "#0B7A6B", hover: "#096A5D", tint: "#E6F4F1" },
        ok: { DEFAULT: "#15803D", tint: "#EDF7F0" },
        attn: { DEFAULT: "#B45309", tint: "#FDF5E9" },
        crit: { DEFAULT: "#B91C1C", hover: "#991B1B", tint: "#FDEEEE" },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Noto Sans Devanagari"', '"Noto Sans Bengali"', '"Noto Sans Tamil"', '"Noto Sans Telugu"',
          '"Noto Sans Gujarati"', '"Noto Sans Kannada"', '"Noto Sans Malayalam"', '"Noto Sans Gurmukhi"', '"Noto Sans Oriya"',
          '"Noto Sans Arabic"', "system-ui", "-apple-system", '"Segoe UI"', "sans-serif"],
        display: ['"Plus Jakarta Sans"', '"Noto Sans Devanagari"', "system-ui", "sans-serif"],
        hindi: ['"Noto Sans Devanagari"', '"Plus Jakarta Sans"', "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Consolas", "monospace"],
      },
      maxWidth: { content: "1200px" },
      boxShadow: {
        raised: "0 1px 2px rgba(15, 29, 44, 0.04), 0 4px 16px rgba(15, 29, 44, 0.06)",
      },
      keyframes: {
        rise: { "0%": { opacity: 0, transform: "translateY(4px)" }, "100%": { opacity: 1, transform: "none" } },
        pulseDot: { "0%,100%": { opacity: 1 }, "50%": { opacity: 0.4 } },
      },
      animation: { rise: "rise .25s ease-out both", pulseDot: "pulseDot 1.4s ease-in-out infinite" },
    },
  },
  plugins: [],
};
