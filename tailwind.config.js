/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0a0c10',
        'bg-surface': '#0f1218',
        'bg-panel': '#1a2030',
        border: '#2a3548',
        hot: '#f59e0b',
        cold: '#38bdf8',
        h2: '#34d399',
        danger: '#f87171',
        warning: '#fb923c',
        text: '#e2e8f0',
        muted: '#64748b',
      },
      fontFamily: {
        display: ['Barlow Condensed', 'sans-serif'],
        body: ['Barlow', 'sans-serif'],
        mono: ['Share Tech Mono', 'monospace'],
      },
    },
  },
  plugins: [],
}
