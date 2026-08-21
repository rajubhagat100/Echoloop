/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#080B12",
        surface: {
          DEFAULT: "#0E131D",
          elevated: "#141A26",
        },
        border: "#252D3A",
        primary: {
          DEFAULT: "#7C5CFF",
        },
        success: "#22C55E",
        warning: "#F59E0B",
        danger: "#EF4444",
        info: "#38BDF8",
        text: {
          primary: "#F5F7FA",
          secondary: "#9AA4B2",
        }
      },
      fontFamily: {
        sans: ["Inter", "sans-serif"],
        mono: ["IBM Plex Mono", "monospace"],
      }
    },
  },
  plugins: [],
}
