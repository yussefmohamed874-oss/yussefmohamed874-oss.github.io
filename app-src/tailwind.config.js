export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: { sans: ['Cairo', 'system-ui', 'sans-serif'] },
      colors: {
        navy: { 50: '#eef3fa', 100: '#d6e2f2', 600: '#1d4478', 700: '#14335e', 800: '#0f2a4d', 900: '#0b1f3a', 950: '#071428' },
        gold: { 400: '#d9b45f', 500: '#c9a24a', 600: '#a8832f' },
      },
    },
  },
  plugins: [],
};
