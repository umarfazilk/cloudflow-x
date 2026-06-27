/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        // Neutral paper / surface scale used for backgrounds & text
        paper: "#f6f7f9",
        surface: "#ffffff",
        line: "#e4e7ec",
        line2: "#edeff2",
        ink: {
          900: "#171a22",
          700: "#3c4250",
          500: "#6b7280",
          400: "#94989f",
        },
        // Single calm primary accent (muted navy) — used sparingly
        brand: {
          50: "#eef2f8",
          100: "#dde5f1",
          200: "#b9c8e0",
          500: "#3a5a85",
          600: "#2c4768",
          700: "#21364f",
        },
        // Status / semantic colors (muted, not neon)
        success: {
          50: "#eef7f1",
          100: "#dcefe2",
          200: "#c2e1cd",
          500: "#3f8f5f",
          600: "#2f7549",
        },
        warning: {
          50: "#fbf3e8",
          100: "#f5e6cc",
          200: "#ecd3a3",
          500: "#b9802c",
          600: "#9a6a1f",
        },
        danger: {
          50: "#fbecec",
          100: "#f5d8d8",
          200: "#ecbcbc",
          500: "#bb4a45",
          600: "#a23a36",
        },
        accent2: {
          50: "#f0eef9",
          100: "#dfdaf0",
          200: "#c4bce3",
          500: "#6a5dab",
          600: "#574a92",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      fontSize: {
        "2xs": ["0.6875rem", { lineHeight: "1rem", letterSpacing: "0.04em" }],
      },
      boxShadow: {
        card: "0 1px 2px 0 rgba(23,26,34,0.04), 0 1px 1px 0 rgba(23,26,34,0.03)",
        raised: "0 2px 10px -2px rgba(23,26,34,0.08)",
      },
      borderRadius: { card: "10px" },
    },
  },
  plugins: [],
};
