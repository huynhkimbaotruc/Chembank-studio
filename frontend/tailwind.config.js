/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        ivory: { DEFAULT: '#FAF9F6', deep: '#F3F1EC' },
        ink: { DEFAULT: '#0F172A', card: '#1E293B', line: '#334155' },
        brand: {
          50: '#EEF4FF', 100: '#DCE7FE', 200: '#BCD1FD', 300: '#8EB1FB', 400: '#5B87F6',
          500: '#3B66EE', 600: '#2A4ED9', 700: '#243FB0', 800: '#23398C', 900: '#22346F',
        },
      },
      fontFamily: {
        sans: ['Inter', '"SF Pro Text"', '"Segoe UI"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', '"SF Mono"', 'Consolas', 'monospace'],
      },
      boxShadow: {
        soft: '0 1px 2px rgba(15,23,42,0.04), 0 1px 3px rgba(15,23,42,0.06)',
        lift: '0 4px 12px rgba(15,23,42,0.08)',
      },
    },
  },
  plugins: [],
};
