# ГеоДок

Справочник геодезиста: AutoCAD / Civil 3D, Excel, ТИМ КРЕДО ДАТ.
Статический сайт (VitePress), деплой на GitHub Pages.

**Сайт: [https://doopath.github.io/geodoc/](https://doopath.github.io/geodoc/)**

Репозиторий: [github.com/doopath/geodoc](https://github.com/doopath/geodoc).
Решение по `base`: project-page, `base: '/geodoc/'` (зафиксировано 2026-12-07;
при переезде на user-page `<user>.github.io` поменять на `base: '/'`).

## Запуск локально

```bash
npm install
npm run docs:dev   # http://localhost:5173/geodoc/
```

## Сборка

```bash
npm run docs:build
```

## Поиск

Встроенный локальный поиск VitePress (minisearch). Ограничение: движок не делает
морфологический анализ — русские слова ищите в форме из текста («теодолитный ход»,
а не «теодолитного хода»); в контенте ключевые слова и EN/RU-синонимы дублируются
явно. Сторонние поисковые движки не подключаются (решение SPEC.md, шаг S4).

## Деплой

GitHub Actions (`.github/workflows/deploy.yml`) → Settings → Pages → Source: GitHub Actions.

## Разработка

Инструкция для агентов и контрибьюторов: [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)
Полная спецификация: [SPEC.md](SPEC.md)