---
title: "Поверхности"
description: "Создание и правка поверхностей, изолинии, объёмы по поверхности"
section: civil3d
tags: [поверхности, tin, изолинии, boundary, breakline]
order: 1
---

Цифровая модель поверхности (surface) — основной продукт обработки материалов полевой съёмки. В Civil 3D поверхность строится из точек, переломных линий (breaklines), границ (boundaries) и изолиний (contours): TIN-триангуляция связывает данные в единую модель, по которой считают объёмы и строят поперечники.

Страница описывает полный цикл: создание поверхности, загрузку данных, правку, изолинии и расчёт объёмов. Импорт самих точек разобран на странице [Обмен данными](/civil3d/exchange).

## Создание поверхности

Два штатных пути:

| Путь | Действие |
|------|----------|
| Лента | `Home` → `Create Ground Data` → `Surfaces` → `Create Surface` |
| Toolspace | `Prospector` → `Surfaces` → ПКМ по коллекции Surfaces → `Create Surface` |

В диалоге `Create Surface` задаются:

| Поле | Описание |
|------|----------|
| Name | имя поверхности в дереве Prospector |
| Type | тип поверхности; по умолчанию `Triangulation Surface` |
| Style | стиль отображения (вид изолиний, сетка треугольников) |
| Description | произвольное описание |
| Render Material | материал 3D-отображения |
| Drawing layer | слой чертежа, на котором создаётся объект поверхности |

Типы поверхностей: `Triangulation Surface` (TIN), `Triangulation Volume Surface`, `Grid Surface`, `Grid Volume Surface`. Для большинства геодезических задач (точки, breaklines, boundaries) нужен тип `Triangulation Surface`.

> Важно (сверено с документацией Autodesk, Create Surface Dialog Box): тип `Triangulation Volume Surface` имеет ограничение — операции правки поверхности для него не поддерживаются (см. раздел «Правка поверхности»).

## Данные поверхности

Поверхность не рисуется «от руки» — она собирается из данных. Источники данных поверхности:

| Источник | Что даёт |
|----------|----------|
| Point Files | каталог точек из файла (через point file format) |
| Point Groups | группа точек чертежа (например, после импорта из каталога) |
| Breaklines | переломные линии: принуждают рёбра триангуляции идти вдоль себя |
| Contours | изолинии из чертежа или файла |
| Boundaries | замкнутые полилинии — внешняя граница, скрытие/показ областей |
| DGM/DEM files | файлы цифровых моделей рельефа |
| Drawing Objects | объекты чертежа (линии, точки) |
| Survey queries | запросы к базе данных съёмки (survey) |

Рекомендуемый порядок загрузки данных (Autodesk):

1. **Breaklines и contours** — скелет рельефа: бровки, подпорные стенки, береговые линии.
2. **Points** — точки каталога (тахеометр, ГНСС).
3. **Boundaries** — сначала внешняя граница (outer), при необходимости hide/show-области.
4. **Edits** — правка результата (см. ниже).

> Важно (сверено с документацией Autodesk, Add Surface Data): TIN строится триангуляцией Делоне. Breaklines принуждают триангуляцию вдоль себя, поэтому их загружают до точек. Boundary — замкнутая полилиния; тип `Hide` скрывает область внутри контура, и скрытые области не участвуют в расчёте объёмов.

## Изолинии

| Задача | Путь |
|--------|------|
| Добавить изолинии из чертежа | `Prospector` → Surfaces → поверхность → `Definition` → `Contours` → ПКМ → `Add` |
| Параметры чтения изолиний | в диалоге `Add Contour Data`: коэффициенты weeding/supplementing |
| Интервал и вид изолиний | стиль поверхности (`Surface style`), а не отдельная команда |

Интервал изолиний выбирают по масштабу плана: для плана 1:2000 типичны интервалы 1 м или 2 м.

Изолинии из чертежа AutoCAD (3D-полилинии с отметками) — типичный источник данных для существующего рельефа; см. [Координатные и графические работы](/autocad/coords).

## Правка поверхности

Два пути вызова операций правки:

| Путь | Действие |
|------|----------|
| Prospector | Surfaces → поверхность → `Definition` → `Edits` → ПКМ |
| Лента | `Modify` → `Edit Surface` |

Операции:

| Операция | Что делает |
|----------|------------|
| `AddSurfacePoint` | добавляет точку в поверхность |
| `DeleteSurfacePoint` | удаляет точку из поверхности |
| `EditSurfacePoint` | редактирует точку |
| `MoveSurfacePoint` | перемещает точку |
| `EditSurfaceSwapEdge` | меняет рёбра триангуляции (swap edges) |
| `DeleteSurfaceLine` | удаляет линию (breakline/boundary) из данных поверхности |
| `SmoothSurface` | сглаживание |
| `SimplifySurface` | упрощение |
| `EditSurfacePaste` | вставка данных поверхности из буфера |
| Raise/Lower surface | подъём или опускание поверхности на заданную величину |
| `RebuildSurface` | перестроение поверхности после изменений |

> Важно (сверено с документацией Autodesk, Edit Surface): операции правки не поддерживаются для поверхностей типа `Triangulation Volume Surface`.

## Объёмы по поверхности

| Инструмент | Путь | Что делает |
|------------|------|------------|
| Volumes Dashboard | `Analyze` → Volumes And Materials | сравнение двух поверхностей: выемка/насыпь (cut/fill) |
| ComputeMaterials | `Analyze` → `COMPUTEMATERIALS` | расчёт объёмов с данными `Data Type = Surface` |

Подробный разбор расчёта объёмов — на странице [Расчёт объёмов](/civil3d/volumes).

## Связь поверхности с другими разделами

| Задача | Где настраивается |
|--------|-------------------|
| Интервал и вид изолиний | стиль поверхности (`Surface style`), а не отдельная команда |
| Точки из каталога | импорт точек — см. [Обмен данными](/civil3d/exchange) |
| Профиль по рельефу | `Home` → `Profile` → `Create Surface Profile` — см. [Трассы и профили](/civil3d/alignments) |
| Поверхности коридора (Top/Datum) | `Corridor Properties` — см. [Коридоры](/civil3d/corridors) |
| Объёмы по поверхности | `Volumes Dashboard`, `COMPUTEMATERIALS` — см. [Расчёт объёмов](/civil3d/volumes) |
| Перенос поверхности между чертежами | LandXML — см. [Обмен данными](/civil3d/exchange) |

## Частые ошибки

| Симптом | Причина | Решение |
|---------|---------|---------|
| Поверхность «растекается» за пределы участка | не задана внешняя граница | добавить `outer` boundary по границе участка |
| Странные «поля» и пики между точками | не загружены breaklines | добавить бровки и переломные линии до точек |
| Скрытая область участвует в объёмах | область не помечена как `Hide` | изменить тип boundary |
| Изолиний нет на чертеже | изолинии не добавлены в данные поверхности | `Definition` → `Contours` → `Add` |

## Мини-воркфлоу: «точки и бровки → поверхность»

**Программа:** [Civil 3D] · **Время:** 30–60 мин на участок

1. **[Civil 3D]** Импортируйте каталог точек в группу (см. [Обмен данными](/civil3d/exchange)).
2. **[Civil 3D]** `Home` → `Create Ground Data` → `Surfaces` → `Create Surface`: имя, тип `Triangulation Surface`, слой.
3. **[Civil 3D]** `Prospector` → Surfaces → поверхность → `Definition` → загрузите данные: сначала breaklines и contours, затем группу точек, затем outer boundary.
4. **[Civil 3D]** Перестройте поверхность (`RebuildSurface`), задайте стиль с нужным интервалом изолиний.
5. **[Civil 3D]** Проверьте модель: `Analyze` → Inquiry — отметки в контрольных точках.

### Результат и проверка

- Число точек в группе = числу строк каталога.
- Контрольная отметка (Inquiry по точке каталога) совпадает с каталогом.
- Изолинии не выходят за outer boundary.
- Модель не имеет «острых пиков» между точками — если есть, добавьте breaklines.

## Источники

- Autodesk Help: Create Surface, surface types, Add Surface Data (boundaries, breaklines, contours, point files) — help.autodesk.com (Civil 3D User Guide 2025–2027)
- Autodesk Help: Add Contour Data, weeding/supplementing factors — help.autodesk.com
- Autodesk Help: Edit Surface tools (AddSurfacePoint, EditSurfaceSwapEdge, RebuildSurface и др.) — help.autodesk.com
- Autodesk Help: Volumes Dashboard, ComputeMaterials — help.autodesk.com
- Проверено: 2026-12.