/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Orbitron", "Rajdhani", "system-ui", "sans-serif"],
        mono: ["SF Mono", "Fira Mono", "monospace"],
      },
    },
  },
  plugins: [],
}
