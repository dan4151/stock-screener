/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: {
          primary: '#1a1d23',
          secondary: '#21252d',
          card: '#272b34',
          hover: '#2e3340',
        },
        bull: '#00e89d',
        bear: '#ff4d6a',
        warn: '#ffd866',
        info: '#4d8eff',
        muted: '#8892a4',
        border: '#323845',
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'DM Mono', 'Fira Code', 'monospace'],
        sans: ['DM Sans', 'Inter', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
