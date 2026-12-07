import { defineConfig } from 'vitepress'

export default defineConfig({
  lang: 'ru-RU',
  title: 'ГеоДок',
  description: 'Справочник геодезиста: AutoCAD/Civil 3D, Excel, ТИМ КРЕДО ДАТ',

  // Project-page на GitHub Pages: base = '/<имя-репозитория>/' (решение S0, 2026-12-07)
  base: '/geodoc/',

  head: [
    // href синхронно с base (решение S0): VitePress не переписывает head-ссылки.
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/geodoc/favicon.svg' }],
  ],

  themeConfig: {
    nav: [
      { text: 'Главная', link: '/' }
    ],
    sidebar: {},
    search: { provider: 'local' },
    outline: { label: 'На этой странице', level: [2, 3] },
    docFooter: { prev: 'Назад', next: 'Далее' },
    lastUpdated: { text: 'Обновлено' }
  }
})