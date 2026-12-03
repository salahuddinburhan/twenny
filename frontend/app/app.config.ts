// Nuxt UI theme for the Retro '70s TV Quiz look. The palettes are defined in assets/css/main.css.
export default defineAppConfig({
  ui: {
    colors: {
      primary: 'tangerine',
      secondary: 'lagoon',
      success: 'lagoon',
      info: 'lagoon',
      warning: 'mustard',
      error: 'rust',
      neutral: 'cocoa',
    },
    button: {
      slots: { base: 'rounded-full font-bold' },
    },
    input: {
      slots: { base: 'rounded-full' },
    },
    card: {
      slots: { root: 'rounded-2xl' },
    },
  },
})
