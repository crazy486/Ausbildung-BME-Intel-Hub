/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef6f8',
          100: '#d6eaef',
          200: '#b0d6e0',
          300: '#7bb9ca',
          400: '#4396ae',
          500: '#1b7791',
          600: '#0f5c73',
          700: '#0e4d5d',
          800: '#103f4d',
          900: '#113541',
        },
        paper: {
          DEFAULT: '#F7F6F2',
          elevated: '#FFFFFF',
          muted: '#EFECE6',
          border: '#E4E1D8',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          '"PingFang SC"',
          '"Noto Sans SC"',
          '"Hiragino Sans GB"',
          '"Microsoft YaHei"',
          'sans-serif',
        ],
        mono: [
          '"JetBrains Mono"',
          '"SF Mono"',
          'ui-monospace',
          'Menlo',
          'Monaco',
          'Consolas',
          'monospace',
        ],
      },
      maxWidth: {
        workbench: '1440px',
      },
    },
  },
  plugins: [],
};
