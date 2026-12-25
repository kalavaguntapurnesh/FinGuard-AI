/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#0B1220",
        slate: "#14243A",
        teal: "#14B8A6",
        sky: "#38BDF8",
        pearl: "#F1F5F9",
      },
      boxShadow: {
        panel: "0 24px 70px rgba(2, 8, 23, 0.28)",
      },
    },
  },
  plugins: [],
};
