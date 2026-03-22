import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
    "./store/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#14211d",
        oat: "#f6f0dd",
        saffron: "#f1ab3d",
        ember: "#d66b2d",
        moss: "#73937e",
        shell: "#fffaf1"
      },
      boxShadow: {
        panel: "0 18px 50px rgba(20, 33, 29, 0.12)"
      },
      fontFamily: {
        display: ["Georgia", "Times New Roman", "serif"],
        body: ["Trebuchet MS", "Segoe UI", "sans-serif"]
      }
    }
  },
  plugins: []
};

export default config;
