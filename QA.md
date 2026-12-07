# QA-отчёт (S13)

Дата: 2026-12-07. Область: весь сайт ГеоДок (docs/) на VitePress 1.6.4.
Метод: `npm run docs:build` (0 ошибок, 0 предупреждений, dead-link check включён), статический grep по dist/, браузерные проверки через agent-browser (headless Chromium, preview-сервер `npm run docs:preview`, порт 4173), PDF-рендер print-медиа.

## Чек-лист FR (MVP)

| FR | Требование | Результат | Как проверялось |
|----|-----------|-----------|-----------------|
| FR-1 | Поиск клиентский + хоткей | ✓ | Ctrl+K открывает .VPLocalSearchBox; запрос «теодолитный ход» → 32 результата; клик → переход на /excel/templates.html#теодолитный-ход |
| FR-2 | Верхнее меню + sidebar + хлебные крошки + prev/next | ✓ | Верхнее меню и sidebar рендерятся; prev/next в футере страницы (docFooter «Назад»/«Далее», config.mts). Хлебные крошки — по эквивалентности из SPEC.md:529 (sidebar + заголовки страниц); отдельного breadcrumb-компонента в default-теме VitePress нет |
| FR-3 | Кнопка «копировать» у кода | ✓ | Встроенная button.copy на кодовых блоках; содержимое буфера проверено перехватом navigator.clipboard.writeText на /autocad/coords (текст «; план теодолитного хода… POINT …» скопирован) |
| FR-4 | Тема: переключатель, запоминание, дефолт системная | ✓ | Клик .VPNavBarAppearance → html.dark; localStorage `vitepress-theme-appearance`='dark' сохраняется после reload; без ключа — системная (prefers-color-scheme, инлайн-скрипт в head) |
| FR-5 | От 360px, таблицы — горизонтальный скролл | ✓ | Viewport 360×740: table overflow-x:auto (scrollWidth 347 > clientWidth 312), body.scrollWidth=360 (страница не переполняется); гамбургер-меню и sidebar существуют |
| FR-6 | Якоря на заголовках (hover) | ✓ | 7 header-anchor ссылок на /practice/traverse |
| FR-7 | 404 на русском с ссылками на разделы | ✓ (исправлено) | Сначала сломан: английский «PAGE NOT FOUND», при прямом /404.html — пустой контент. Фикс описан ниже. После фикса: unknown URL и прямой /404.html → русский 404 с 5 ссылками на разделы; head 404.html русский (title/description/og) |
| FR-8 | Печать @media print без шапки/меню/тёмной темы | ✓ | PDF через agent-browser pdf на /cheatsheets/excel-formulas: контент (формулы, таблицы) на месте; UI-строки навигации отсутствуют (единственное «Ctrl+;» — контент шпаргалки про горячие клавиши Excel); 2 страницы, page-break-правила работают (tr не рвётся, thead повторяется); print-блок custom.css задаёт белый фон и тёмный текст |
| FR-9 | description на каждой странице, og-теги, sitemap | ✓ (исправлено) | Сначала отсутствовали: og-тегов не было вообще, sitemap не генерировался, description не было на index.md и 404.md. Фикс описан ниже. После: og:title/og:description/og:type + twitter:card на всех страницах; sitemap.xml — 38 URL |
| FR-12 | Подсказки `<details>` свёрнуты + стилизованы | ✓ | На /practice/traverse 8 `<details>`, все свёрнуты (open=0); рамка border-left 3px акцентного цвета (#0f766e), summary акцентный |
| FR-13 | 5 задач по структуре 4.5.1, контрольные скриптом + независимым верификатором | ✓ | `python3 tools/verify_practice.py` → RESULT: PASS (независимый пересчёт всех 5 задач); таблицы страниц сверены с выводом task1–5.py (task3/4/5 — 0 расхождений; task1 — числа инлайн в абзаце, совпадают; task2 — таблица «True coordinates» исключена намеренно: журнал преподавателя) |
| FR-14 | Генератор: клиентский, 5 семейств, seeded-RNG, seed в URL, скрытый ответ | ✓ | `python3 tools/verify_gen.py` → RESULT: PASS (10 seed × 5 семейств G1–G5 = 50 задач; детерминизм; независимый Python-пересчёт из разбора таблицы/легенды; допуски ≤0.01 м / 1″ / 0.5 м³); браузер: ?seed=12345&family=G1 рендерит сразу, тот же seed → та же задача, смена семейства → другое семейство, ответ скрыт в `<details>` |

Итого: 12 из 12 FR MVP закрыты (изначально 3 FR сломаны/отсутствовали — исправлены в этом прогоне).

## Найденное и исправленное

1. **FR-9 — нет og-тегов и sitemap.** Добавлены `sitemap: { hostname: 'https://doopath.github.io/geodoc/' }` и `transformPageData` в `docs/.vitepress/config.mts` (паттерн из официальной документации VitePress); `description` добавлены в frontmatter `docs/index.md` и `docs/404.md`.
2. **FR-7 — 404 на английском и пустой при прямом заходе.** Причины: (а) VitePress собирает 404.html с намеренно пустым `#app` (SSR-контент 404.md выбрасывается), а клиентский fallback — встроенный английский NotFound.vue; (б) при прямом заходе на /404.html грузится lean-чанк 404.md без контента. Фикс: компонент `docs/.vitepress/theme/NotFound.vue` (русский, 5 ссылок на разделы + главная); обёртка Layout в `docs/.vitepress/theme/index.ts` пробрасывает слот `not-found` (unknown URL) и `page-top` при прямом заходе на 404.md (`relativePath === '404.md' && !isNotFound`); тело `docs/404.md` очищено (frontmatter сохранён — он кормит head 404.html и og). Русский 404-интерфейс теперь один: NotFound.vue.
3. **(S12, попутно) Компонент не регистрировался:** theme API — `enhanceApp(ctx)`, а не `enhance({ app })`; исправлено в `docs/.vitepress/theme/index.ts` до этого QA-прогона.

## Размер бандла и внешние запросы

- `docs/.vitepress/dist` — 3.8 MB (включая локальные шрифты Inter woff2).
- Крупнейшие JS-чанки: localSearchIndex 471 KB (индекс локального поиска), framework 118 KB, theme 81 KB, VPLocalSearchBox 64 KB — все локальные.
- Внешних ресурсных запросов в HTML нет (внешние URL присутствуют только как href-ссылки: moodle.nnst.ru, github.com, credo-dialogue.ru, vitepress.dev).

## Вывод

Сборка зелёная: 0 ошибок, 0 предупреждений. Все 12 FR MVP закрыты. Найденные дефекты (og/sitemap/description, английский 404, пустой прямой /404.html) исправлены и проверены в браузере.
