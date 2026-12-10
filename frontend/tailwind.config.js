/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#172b3a',
        muted: '#71808b',
        brand: {
          50: '#eff6ff',
          100: '#dbeafe',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
        },
        canvas: '#f8fafc',
      },
      boxShadow: {
        soft: '0 12px 36px rgba(23, 43, 58, 0.07)',
      },
    },
  },
  plugins: [],
}
