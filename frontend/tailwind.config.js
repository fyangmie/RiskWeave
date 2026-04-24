module.exports = {
  content: [
    './src/app/**/*.{js,jsx}',
    './src/components/**/*.{js,jsx}',
    './src/lib/**/*.{js,jsx}',
  ],
  theme: {
    extend: {
      colors: {
        ink: '#08111f',
        panel: '#101b2d',
        panel2: '#13233a',
        edge: 'rgba(148, 163, 184, 0.14)',
        glow: '#35c5ff',
        riskLow: '#22c55e',
        riskMid: '#f59e0b',
        riskHigh: '#ef4444',
      },
      boxShadow: {
        soft: '0 18px 60px rgba(4, 10, 24, 0.35)',
      },
      backgroundImage: {
        grid: 'linear-gradient(rgba(148,163,184,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,0.08) 1px, transparent 1px)',
      },
    },
  },
  plugins: [],
};
