/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        // Fraunces for headings/wordmark — an editorial serif with enough
        // quirk to read as "a registrar's letterhead", not another SaaS deck.
        display: ["Fraunces", "ui-serif", "Georgia", "serif"],
        sans: ["IBM Plex Sans", "ui-sans-serif", "system-ui", "sans-serif"],
        // Certificate IDs, timestamps, tokens — a ledger-entry / typewriter feel.
        mono: ["IBM Plex Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        paper: {
          50: "#fdfbf6",
          100: "#f7f1e4",
          200: "#ece1c8",
          300: "#dccca0",
        },
        ink: {
          900: "#1c1a1f",
          700: "#39353d",
          500: "#655f6a",
          300: "#9a93a0",
        },
        seal: {
          50: "#fbeeee",
          100: "#f2d4d5",
          400: "#a64450",
          500: "#8a2e39",
          600: "#6f2029",
          700: "#571620",
        },
        gold: {
          400: "#c9a24b",
          500: "#ab8433",
          600: "#8a6825",
        },
        forest: {
          50: "#eef2ec",
          400: "#4d6b45",
          500: "#3c5535",
          600: "#2e4229",
        },
      },
      backgroundImage: {
        // A near-invisible paper grain — CSS-only, no image asset.
        grain: "radial-gradient(rgba(28,26,31,0.035) 0.5px, transparent 0.5px)",
      },
      backgroundSize: {
        grain: "3px 3px",
      },
      boxShadow: {
        stamp: "0 1px 0 rgba(28,26,31,0.08), 0 1px 3px rgba(28,26,31,0.06)",
      },
    },
  },
  plugins: [],
};
