/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'] },
      colors: { ink: '#17201b', forest: '#101713', lime: '#d8f36b' },
      boxShadow: { soft: '0 2px 12px rgba(24,38,26,.05)' }
    }
  },
  plugins: []
}
