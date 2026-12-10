/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#0F172A',
        navy: {
          DEFAULT: '#1E3A8A',
          dark: '#172554',
        },
        muted: '#475569',
        brand: {
          50: '#eff6ff',
          100: '#dbeafe',
          500: '#1e3a8a',
          600: '#1e3a8a',
          700: '#172554',
        },
        canvas: '#f8fafc',
      },
      fontFamily: {
        sans: ['IBM Plex Sans', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        serif: ['IBM Plex Serif', 'Georgia', 'serif'],
      },
      boxShadow: {
        soft: '0 12px 36px rgba(23, 43, 58, 0.07)',
      },
    },
  },
  plugins: [],
}
