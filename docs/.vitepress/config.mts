import { defineConfig } from 'vitepress'

export default defineConfig({
  lang: 'ru-RU',
  title: 'ГеоДок',
  description: 'Справочник геодезиста: AutoCAD/Civil 3D, Excel, ТИМ КРЕДО ДАТ',

  // Project-page на GitHub Pages: base = '/<имя-репозитория>/' (решение S0, 2026-12-07)
  base: '/geodoc/',

  // FR-9: sitemap.xml; base appended to hostname (официальное требование VitePress)
  sitemap: {
    hostname: 'https://doopath.github.io/geodoc/',
  },

  // Favicon-ссылки. В build их добавляет transformHead (HTML страниц собирается
  // пайплайном рендера, transformIndexHtml туда не доезжает); в dev — плагин
  // ниже: raw-шаблон без head-ссылок до JS-гидрации, браузер успевает сделать
  // probe /favicon.ico и не перечитывает фавикон после динамической вставки.
  // config.head намеренно пуст, чтобы не дублировать ссылки при гидрации.
  // href синхронно с base (решение S0): VitePress не переписывает head-ссылки.
  transformHead() {
    return [
      ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: '/geodoc/favicon.png' }],
      ['link', { rel: 'apple-touch-icon', sizes: '180x180', href: '/geodoc/apple-touch-icon.png' }],
    ]
  },

  vite: {
    plugins: [
      {
        name: 'gd-favicon-static',
        transformIndexHtml(html) {
          const links = [
            '<link rel="icon" type="image/png" sizes="32x32" href="/geodoc/favicon.png">',
            '<link rel="apple-touch-icon" sizes="180x180" href="/geodoc/apple-touch-icon.png">',
          ].join('\n    ')
          return html.replace('</head>', `\n    ${links}\n  </head>`)
        },
      },
    ],
  },

  // FR-9: og-теги на каждой странице (официальный паттерн VitePress — transformPageData)
  transformPageData(pageData) {
    const title =
      pageData.frontmatter.layout === 'home'
        ? 'ГеоДок'
        : `${pageData.title} | ГеоДок`
    pageData.frontmatter.head ??= []
    pageData.frontmatter.head.push(
      ['meta', { property: 'og:title', content: title }],
      ['meta', { property: 'og:description', content: pageData.description ?? '' }],
      ['meta', { property: 'og:type', content: 'website' }],
      ['meta', { name: 'twitter:card', content: 'summary' }],
    )
  },

  themeConfig: {
    // VPImage применяет withBase сам — путь БЕЗ префикса /geodoc/ (в отличие
    // от head-ссылок, которые VitePress не переписывает).
    logo: '/logo.png',
    nav: [
      { text: 'Главная', link: '/' },
      { text: 'AutoCAD / Civil 3D', link: '/autocad/commands' },
      { text: 'Excel', link: '/excel/formulas' },
      { text: 'КРЕДО ДАТ', link: '/credo-dat/overview' },
      { text: 'Справочник', link: '/reference/terms' },
      { text: 'Практика', link: '/practice/traverse' },
    ],
    sidebar: {
      '/autocad/': [
        {
          text: 'AutoCAD',
          items: [
            { text: 'Команды и горячие клавиши', link: '/autocad/commands' },
            { text: 'Координатные работы', link: '/autocad/coords' },
            { text: 'Печать и выпуск', link: '/autocad/plot' },
            { text: 'Типовые сценарии', link: '/autocad/scenarios' },
          ],
        },
      ],
      '/civil3d/': [
        {
          text: 'Civil 3D',
          items: [
            { text: 'Поверхности', link: '/civil3d/surfaces' },
            { text: 'Трассы и профили', link: '/civil3d/alignments' },
            { text: 'Коридоры', link: '/civil3d/corridors' },
            { text: 'Расчёт объёмов', link: '/civil3d/volumes' },
            { text: 'Обмен данными', link: '/civil3d/exchange' },
          ],
        },
      ],
      '/excel/': [
        {
          text: 'Excel',
          items: [
            { text: 'Формулы: базовые и тригонометрия', link: '/excel/formulas' },
            { text: 'Прикладные расчёты', link: '/excel/survey-calc' },
            { text: 'Обработка каталогов точек', link: '/excel/data' },
            { text: 'Журналы и шаблоны', link: '/excel/templates' },
            { text: 'Макросы VBA', link: '/excel/vba' },
            { text: 'Типовые сценарии', link: '/excel/scenarios' },
          ],
        },
      ],
      '/credo-dat/': [
        {
          text: 'ТИМ КРЕДО ДАТ',
          items: [
            { text: 'Обзор', link: '/credo-dat/overview' },
            { text: 'Проект и настройки', link: '/credo-dat/projects' },
            { text: 'Импорт полевых данных', link: '/credo-dat/field-data' },
            { text: 'Уравнивание сетей', link: '/credo-dat/networks' },
            { text: 'Цифровая модель местности', link: '/credo-dat/dtm' },
            { text: 'Выгрузка результатов', link: '/credo-dat/export' },
          ],
        },
      ],
      '/reference/': [
        {
          text: 'Справочник',
          items: [
            { text: 'Термины и определения', link: '/reference/terms' },
            { text: 'Системы координат и проекции', link: '/reference/coord-systems' },
            { text: 'Нормативка и документация', link: '/reference/docs-norms' },
          ],
        },
      ],
      '/practice/': [
        {
          text: 'Практика',
          items: [
            { text: 'Как работать с задачами', link: '/practice/' },
            { text: 'Задача 1. Теодолитный ход', link: '/practice/traverse' },
            { text: 'Задача 2. Тахеометрия', link: '/practice/tacheo' },
            { text: 'Задача 3. Нивелирный ход', link: '/practice/leveling' },
            { text: 'Задача 4. Разбивка здания', link: '/practice/setting-out' },
            { text: 'Задача 5. Земляные работы', link: '/practice/volumes' },
            { text: 'Генератор задач', link: '/practice/generator' },
          ],
        },
      ],
      '/cheatsheets/': [
        {
          text: 'Шпаргалки',
          items: [
            { text: 'Команды AutoCAD: выживание', link: '/cheatsheets/autocad-commands' },
            { text: 'Формулы Excel для геодезиста', link: '/cheatsheets/excel-formulas' },
            { text: 'Civil 3D: воркфлоу поверхности', link: '/cheatsheets/civil3d-surfaces' },
            { text: 'КРЕДО ДАТ: типовой цикл', link: '/cheatsheets/credo-dat-cycle' },
          ],
        },
      ],
    },
    search: {
      provider: 'local',
      // Тема читает переводы только из search.options.translations (support/translation.js).
      options: {
        translations: {
          button: { buttonText: 'Поиск', buttonAriaLabel: 'Поиск' },
          modal: {
            displayDetails: 'Подробный список',
            resetButtonTitle: 'Сбросить',
            backButtonTitle: 'Закрыть поиск',
            noResultsText: 'Нет результатов по запросу',
            footer: {
              selectText: 'Выбрать',
              selectKeyAriaLabel: 'Enter',
              navigateText: 'Листать',
              navigateUpKeyAriaLabel: 'Стрелка вверх',
              navigateDownKeyAriaLabel: 'Стрелка вниз',
              closeText: 'Закрыть',
              closeKeyAriaLabel: 'Escape',
            },
          },
        },
      },
    },
    outline: { label: 'На этой странице', level: [2, 3] },
    docFooter: { prev: 'Назад', next: 'Далее' },
    lastUpdated: { text: 'Обновлено' },
    sidebarMenuLabel: 'Меню',
    darkModeSwitchLabel: 'Тема',
    lightModeSwitchTitle: 'Светлая тема',
    darkModeSwitchTitle: 'Тёмная тема',
    returnToTopLabel: 'Наверх',
    footer: { message: 'Неофициальный справочный проект. Все товарные знаки принадлежат правообладателям.' },
  },
})