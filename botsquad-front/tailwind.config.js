/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    "./src/**/*.{html,ts}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#0f172a",
        surface: "#111827",
        primary: "#6366f1",
        accent: "#22d3ee",
        border: "rgba(255,255,255,0.10)",
        muted: "rgba(255,255,255,0.60)",
      },
      borderRadius: {
        control: "0.75rem",
        card: "1rem",
        pill: "9999px",
      },
      boxShadow: {
        "elev-1": "0 1px 2px rgba(0,0,0,0.25)",
        "elev-2": "0 12px 40px rgba(0,0,0,0.45)",
        "elev-3": "0 24px 80px rgba(0,0,0,0.55)",
        "glow-primary":
          "0 0 0 1px rgba(99,102,241,0.35), 0 16px 48px rgba(99,102,241,0.25)",
      },
      spacing: {
        gutter: "1rem",
        panel: "1.5rem",
        control: "0.625rem",
      },
      width: {
        sidebar: "17rem",
        sidebarCollapsed: "5.25rem",
      },
    },
  },
  plugins: [],
}
