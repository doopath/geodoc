---
title: "Шпаргалка: Civil 3D — воркфлоу поверхности"
description: "Печатная шпаргалка: создание поверхности, данные, порядок операций, правка"
section: cheatsheets
tags: [шпаргалка, civil3d, поверхности]
order: 3
---

Минимальный воркфлоу TIN-поверхности в Civil 3D. Подробно — [Поверхности](/civil3d/surfaces).

## Создание поверхности

| Что нужно | Путь / команда | Примечание |
|-----------|----------------|------------|
| Создать поверхность | Home → Create Ground Data → Surfaces → Create Surface | В диалоге: Type = Triangulation Surface, Name, Style, слой |
| Альтернатива | Prospector → Surfaces → ПКМ → Create Surface | — |
| Типы поверхностей | Triangulation, Triangulation Volume, Grid, Grid Volume | Объёмные типы — расчёт объёмов между поверхностями |

## Данные поверхности (Prospector → Definition)

| Данные | Что добавляет | Примечание |
|--------|---------------|------------|
| Point Groups | TIN из точек группы | Основной источник для съёмки |
| Breaklines | 3D-полилинии/линии чертежа | Принуждают триангуляцию вдоль себя |
| Contours | Изолинии из чертежа | Add Contour Data (факторы мытья/сгущения) |
| Boundaries | Замкнутые полилинии | Outer — внешняя граница; Hide/Show — обрезка |
| Drawing Objects | Объекты чертежа (линии, полилинии) | — |
| Point Files / DGM/DEM | Файлы точек, растровые модели | — |

## Порядок операций

| № | Операция | Почему так |
|---|----------|------------|
| 1 | Breaklines + contours | Структура рельефа задаётся сначала |
| 2 | Points (группы точек) | Точки заполняют триангуляцию |
| 3 | Boundaries (сначала внешняя) | Обрезка области расчёта; скрытые области не участвуют в объёмах |
| 4 | Правки | Добавить/удалить точки, swap рёбер, сгладить, упростить |

## Правка (Modify → Edit Surface; Prospector → Definition → Edits)

| Что нужно | Команда / инструмент | Примечание |
|-----------|----------------------|------------|
| Точки | AddSurfacePoint, DeleteSurfacePoint, EditSurfacePoint, MoveSurfacePoint | — |
| Рёбра | EditSurfaceSwapEdge | Swap диагонали треугольников |
| Линии | DeleteSurfaceLine | — |
| Гладкость | SmoothSurface, SimplifySurface | — |
| Перестроить | RebuildSurface | После ручных правок |

> Важно: edit-операции не поддерживаются для TIN Volume surfaces.

## Изолинии и отображение

| Что нужно | Где | Примечание |
|-----------|-----|------------|
| Интервал изолиний | Surface style (стиль поверхности) | Отдельной команды нет: интервал и вид — в стиле |
| Подписи изолиний | Стиль поверхности | — |

## Мини-воркфлоу: «Точки и бровки — поверхность»

1. `[Civil 3D]` Импортируйте точки (Home → Create Ground Data → Points → Point Creation Tools → Import Points), соберите их в группу.
2. `[Civil 3D]` Создайте поверхность (Create Surface), в Prospector добавьте Point Group и Breaklines.
3. `[Civil 3D]` Добавьте внешнюю Boundary, проверьте результат в стиле с изолиниями.

**Результат и проверка:** поверхность отображается в Plan; интервал изолиний — по стилю; объёмы между поверхностями — [Расчёт объёмов](/civil3d/volumes) (Volumes Dashboard).

## Источники

- Autodesk Help: Create Surface (Command); Surface Data (User Guide); Edit Surface Tools — help.autodesk.com.
- Проверено: 2026-12.