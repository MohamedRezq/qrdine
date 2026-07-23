import type { Config } from 'tailwindcss'

const preset: Partial<Config> = {
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#0D6B56',
          50: '#E8F5F1',
          100: '#C5E6DC',
          200: '#9FD4C6',
          300: '#71BBA9',
          400: '#3E9C85',
          500: '#0D6B56',
          600: '#0A5A47',
          700: '#084838',
          800: '#053628',
          900: '#022419',
        },
        accent: {
          DEFAULT: '#F5A623',
          50: '#FEF7E8',
          100: '#FDEBC5',
          200: '#FBDA91',
          300: '#F9C75D',
          400: '#F7B53B',
          500: '#F5A623',
          600: '#E0921A',
          700: '#C07B14',
          800: '#9F640E',
          900: '#7D4E08',
        },
        dark: '#0F1923',
      },
      fontFamily: {
        sans: ['Inter', 'Cairo', 'system-ui', 'sans-serif'],
        display: ['Space Grotesk', 'sans-serif'],
        arabic: ['Cairo', 'sans-serif'],
      },
      borderRadius: {
        '4xl': '2rem',
      },
    },
  },
}

export default preset
