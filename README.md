# ГеоДок

Справочник геодезиста: AutoCAD / Civil 3D, Excel, ТИМ КРЕДО ДАТ.
Статический сайт (VitePress), деплой на GitHub Pages.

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

## Деплой

GitHub Actions (`.github/workflows/deploy.yml`) → Settings → Pages → Source: GitHub Actions.

## Разработка

Инструкция для агентов и контрибьюторов: [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)
Полная спецификация: [SPEC.md](SPEC.md)