/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: '#123B35',
          dark: '#0C2A25',
          light: '#1A524A',
          muted: '#2A6B60',
        },
        mint: {
          DEFAULT: '#EAF5F0',
          strong: '#D4EAE0',
          border: '#C5DDD2',
        },
        amberwarm: {
          DEFAULT: '#E8A94B',
          dark: '#B87B1E',
          soft: '#FCF3E1',
        },
        surface: {
          DEFAULT: '#F7F9F8',
          card: '#FFFFFF',
          subtle: '#F1F5F3',
        },
        slateink: {
          DEFAULT: '#263746',
          muted: '#526576',
          soft: '#7A8C9B',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(18, 59, 53, 0.05), 0 1px 2px rgba(18, 59, 53, 0.03)',
        elevated: '0 10px 30px rgba(18, 59, 53, 0.09)',
      },
    },
  },
  plugins: [],
};
