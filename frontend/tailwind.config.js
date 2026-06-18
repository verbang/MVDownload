/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Microsoft YaHei"', '"Microsoft JhengHei"', 'system-ui', 'sans-serif'],
        mono: ['"Cascadia Mono"', '"Consolas"', 'monospace'],
      },
      colors: {
        surface: {
          page: '#e8e6e1',
          card: '#f2f0ec',
          cardHover: '#f7f5f1',
          sidebar: '#2a2926',
          sidebarHover: '#3a3936',
          sidebarActive: '#4a4945',
          inset: '#dfddd8',
        },
        txt: {
          primary: '#2c2b28',
          secondary: '#5c5b57',
          muted: '#8a8985',
          faint: '#aaa9a5',
          inverse: '#f0eeea',
          sidebar: '#a8a6a1',
          sidebarActive: '#f0eeea',
          sidebarMuted: '#6e6d69',
        },
        line: { DEFAULT: '#d5d3cf', light: '#e0deda' },
        btn: { dark: '#3b3a37', hover: '#4a4945' },
      },
    },
  },
  plugins: [],
}
