// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  modules: ['@nuxt/ui'],
  css: ['~/assets/css/main.css'],

  // The retro theme is a single fixed look (no light/dark switching).
  ui: { colorMode: false },

  // Self-hosted Google Fonts for the retro theme (via @nuxt/fonts, bundled with Nuxt UI).
  fonts: {
    families: [
      { name: 'Righteous', provider: 'google', weights: [400] },
      { name: 'Bungee', provider: 'google', weights: [400] },
      { name: 'Nunito', provider: 'google', weights: [400, 700, 800] },
    ],
  },

  // Icons are bundled into the page, so the installed game works offline and never calls an icon API.
  icon: {
    provider: 'none',
    clientBundle: {
      scan: true,
      icons: [
        // built from template strings, so the scanner can't see them
        'lucide:chevron-up', 'lucide:chevron-down', 'lucide:chevron-left', 'lucide:chevron-right',
        // Nuxt UI's own component icons
        'lucide:arrow-down', 'lucide:arrow-left', 'lucide:arrow-right', 'lucide:arrow-up', 'lucide:arrow-up-right',
        'lucide:check', 'lucide:chevrons-left', 'lucide:chevrons-right', 'lucide:circle-alert', 'lucide:circle-check',
        'lucide:circle-x', 'lucide:copy', 'lucide:copy-check', 'lucide:ellipsis', 'lucide:eye', 'lucide:eye-off',
        'lucide:info', 'lucide:lightbulb', 'lucide:loader-circle', 'lucide:menu', 'lucide:minus', 'lucide:plus',
        'lucide:search', 'lucide:triangle-alert', 'lucide:x',
      ],
    },
  },

  // Client-rendered app: auth state comes from the httpOnly cookie via /api/me.
  ssr: false,

  // Same-origin proxy to FastAPI, so the auth cookie stays first-party and CORS isn't needed.
  routeRules: {
    '/api/**': { proxy: 'http://localhost:8000/api/**' },
  },

  devServer: { port: 3001 },

  app: {
    head: {
      title: 'Twenny',
      meta: [{ name: 'description', content: 'A game show of twenty yes/no questions.' }],
    },
  },

  devtools: { enabled: false },
})
