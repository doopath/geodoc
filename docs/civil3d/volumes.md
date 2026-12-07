---
title: "Расчёт объёмов"
description: "Объёмы земляных работ: поверхности, коридоры, отчёты"
section: civil3d
tags: [объёмы, cut-fill, earthworks, отчёты, материалы]
order: 4
---

Расчёт объёмов земляных работ (cut/fill) в Civil 3D выполняется по двум схемам: сравнение двух поверхностей (существующий рельеф и проектная поверхность) или коридор с sample lines. Результаты оформляются таблицами в чертёж и XML-отчётом.

Страница описывает инструменты ленты `Analyze` → Volumes And Materials. Исходные данные готовятся на страницах [Поверхности](/civil3d/surfaces) и [Коридоры](/civil3d/corridors).

> Примечание: пути и команды даны по EN-интерфейсу. Русская версия Civil 3D — отдельная языковая сборка (язык задаётся при установке); в локализованной версии команды надёжно вызываются английским именем с подчёркиванием: `_ИМЯ`.

## Что нужно для расчёта

| Сценарий | Исходные данные | Инструмент |
|----------|-----------------|------------|
| Between surfaces (между двумя поверхностями) | существующая и проектная поверхности | Volumes Dashboard, ComputeMaterials |
| Вдоль коридора | коридор + sample line group | ComputeMaterials (`Data Type = Corridor Shape`) |

Подготовка данных:

- Для схемы «между поверхностями» подготовьте две поверхности: существующий рельеф и проектную (см. [Поверхности](/civil3d/surfaces) и [Коридоры](/civil3d/corridors)).
- Для схемы «вдоль коридора» подготовьте коридор с поверхностями Top/Datum и sample line group.

## ComputeMaterials

Путь: `Analyze` → панель Volumes And Materials → `ComputeMaterials` (команда `COMPUTEMATERIALS`).

Порядок работы:

1. Выберите alignment и sample line group.
2. Задайте criteria (критерий расчёта): Cut and Fill, Earthworks и др.
3. Настройте Material List — список материалов с параметрами (см. таблицу ниже).

Параметры Material List:

| Параметр | Значения | Описание |
|----------|----------|----------|
| Data Type | Surface / Corridor Shape | источник объёмов: поверхности или сечения коридора |
| Condition | Above / Below / Base / Compare / Include | условие отнесения материала |
| Quantity Type | Cut / Fill / Cut and Refill / Earthworks / Structures | что считать |
| Cut Factor | коэффициент | разрыхление разрабатываемого грунта |
| Fill Factor | коэффициент | уплотнение грунта в насыпи |
| Refill Factor | коэффициент | для типа Cut and Refill |

### Criteria

Criteria задают условие расчёта: Cut and Fill (выемка/насыпь), Earthworks (земляные работы) и другие критерии из списка.

Пример из документации Autodesk: Fill Factor `1.075` соответствует уплотнению грунта до 93 %. Коэффициенты применяются к геометрическому объёму — без них «природный» объём не совпадёт со строительным.

### Пример: земляные работы дороги

Для коридора типична двухматериальная схема: выемка и насыпь.

| Материал | Quantity Type | Коэффициент | Смысл |
|----------|---------------|-------------|-------|
| Разработка (выемка) | Cut | Cut Factor | разрыхление разработанного грунта |
| Насыпь | Fill | Fill Factor | уплотнение грунта в насыпи (пример: 1.075 при уплотнении до 93 %) |

Конкретные значения Cut/Fill Factor берут из проекта производства работ или местных норм — в Civil 3D они задаются вручную в Material List и автоматически не вычисляются.

## Методы подсчёта объёмов

| Метод | Описание |
|-------|----------|
| Average End Area | метод усреднённых торцов (площадей поперечников) |
| Prismoidal | призматоидный метод |
| Composite | комбинированный метод |

> Важно (сверено с документацией Autodesk): поправка на кривизну (curve correction) доступна только для метода Average End Area.

## Выбор метода подсчёта

| Ситуация | Метод |
|----------|-------|
| Стандартная задача земляных работ | Average End Area (на кривых доступна curve correction) |
| Большая доля кривых на трассе | Prismoidal или Composite |

Метод влияет на результат: на участках с кривыми расхождение методов заметно. Сравнение методов — инженерное решение, фиксируемое в задании на расчёт.

## Типовые схемы расчёта

| Схема | Данные | Инструмент | Результат |
|-------|--------|------------|-----------|
| Земляные работы вдоль дороги | коридор + sample lines | `COMPUTEMATERIALS` (Corridor Shape) | объёмы cut/fill по станциям |
| Выемка/насыпь между поверхностями | две поверхности | Volumes Dashboard | cut/fill между поверхностями |
| Сдача объёмов заказчику | таблицы + отчёт | AddTotalVolumeTable, Volume Report | таблицы чертежа + XML-отчёт |

Схему расчёта и метод подсчёта фиксируют в задании до начала работ.

## Volumes Dashboard

Путь: `Analyze` → Volumes And Materials → Volumes Dashboard.

Инструмент сравнивает две поверхности и показывает распределение выемки/насыпи (cut/fill) между ними: объёмы по станциям, таблицы и графики. Типичный сценарий — существующая поверхность и проектная поверхность коридора: dashboard показывает, где нужен срез (cut), а где насыпь (fill).

## Таблицы и отчёты

| Инструмент | Результат |
|------------|-----------|
| `AddTotalVolumeTable` | сводная таблица объёмов в чертёж |
| `AddMaterialVolumeTable` | таблица объёмов по материалу |
| Volume Report (`GenerateQuantitiesReport`) | XML-отчёт по объёмам |

Построение отчёта: команда `GenerateQuantitiesReport` открывает диалог `Report Quantities`; отчёт формируется в XML с применением stylesheet (XSL) — результат можно открыть в браузере или передать в сметный комплект.

## Прочие инструменты панели

| Инструмент | Назначение |
|------------|------------|
| Takeoff | подсчёт объёмов/количеств (takeoff) |
| QTOManager | диспетчер количественных оценок (quantity takeoff) |
| `CreateMassHaulDiagram` | диаграмма перемещения грунта (mass haul) по станциям |
| `EditBalancingOptions` | параметры балансировки объёмов |

## Частые ошибки

| Симптом | Причина | Решение |
|---------|---------|---------|
| Объёмы не считаются | не выбраны alignment и sample line group | выбрать оба в `COMPUTEMATERIALS` |
| Объём «не тот» | не заданы Cut/Fill Factor | задать коэффициенты разрыхления/уплотнения |
| Таблица пустая | материал не добавлен в Material List | добавить материал с Condition/Quantity Type |
| Невязка с ручным расчётом | другой метод подсчёта | сверить метод (Average End Area / Prismoidal / Composite) |
| Отчёт содержит не те объёмы | не те материалы выбраны в Material List | сверить Condition и Quantity Type с заданием на расчёт |

## Мини-воркфлоу: «коридор → объёмы земляных работ»

**Программа:** [Civil 3D] · **Время:** 30–60 мин на участок трассы

1. **[Civil 3D]** Подготовьте коридор с поверхностями Top/Datum (см. [Коридоры](/civil3d/corridors)).
2. **[Civil 3D]** Создайте sample line group вдоль трассы (`CREATESAMPLELINES`).
3. **[Civil 3D]** `Analyze` → `COMPUTEMATERIALS`: выберите alignment и sample line group, criteria Cut and Fill.
4. **[Civil 3D]** В Material List настройте материал: Data Type = Corridor Shape, Quantity Type = Cut/Fill, задайте Cut Factor и Fill Factor.
5. **[Civil 3D]** Добавьте `AddTotalVolumeTable` и/или `AddMaterialVolumeTable` в чертёж.
6. **[Civil 3D]** Сформируйте отчёт: `GenerateQuantitiesReport` → диалог `Report Quantities`.

### Результат и проверка

- В таблицах есть диапазон станций, соответствующий sample line group.
- Геометрический объём и объём с коэффициентами различаются — коэффициенты применены.
- XML-отчёт открывается и содержит те же цифры, что и таблицы чертежа.

## Источники

- Autodesk Help: Compute Materials (COMPUTEMATERIALS), Material List (Data Type, Condition, Quantity Type, factors) — help.autodesk.com (Civil 3D User Guide 2025–2027)
- Autodesk Help: volume calculation methods (Average End Area, Prismoidal, Composite), curve correction — help.autodesk.com
- Autodesk Help: Volumes Dashboard — help.autodesk.com
- Autodesk Help: Add Total Volume Table, Add Material Volume Table, Volume Report (GenerateQuantitiesReport) — help.autodesk.com
- Autodesk Support: расчёт cut/fill между поверхностями — autodesk.com/support
- Проверено: 2026-12.