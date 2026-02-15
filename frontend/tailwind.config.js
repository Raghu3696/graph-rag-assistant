/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          300: '#93c5fd',
          400: '#60a5fa',
          500: '#4f6ef7',
          600: '#3b56e8',
        },
      },
    },
  },
  plugins: [],
}
