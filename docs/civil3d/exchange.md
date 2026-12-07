---
title: "Обмен данными"
description: "Точки CSV/LandXML/DWG, связка Civil 3D и КРЕДО ДАТ"
section: civil3d
tags: [csv, landxml, точки, импорт-экспорт, кредо-дат]
order: 5
---

Обмен данными — стык полевого цикла (тахеометр, ГНСС, КРЕДО ДАТ) с проектным (Civil 3D). Основные форматы: point file (CSV-каталоги точек), LandXML (поверхности, трассы, профили), DXF/DWG. В конце страницы — полный воркфлоу «точечный каталог → поверхность → объёмы».

> Примечание: пути и команды даны по EN-интерфейсу. Русская версия Civil 3D — отдельная языковая сборка (язык задаётся при установке); в локализованной версии команды надёжно вызываются английским именем с подчёркиванием: `_ИМЯ`.

## Импорт точек в Civil 3D

| Путь | Действие |
|------|----------|
| Лента | `Insert` → `Import` → `Points from File` |
| Панель создания точек | `Home` → `Create Ground Data` → `Points` → `Point Creation Tools` → кнопка `Import Points` |

Для импорта нужен **point file format** — описание раскладки файла (какие поля, в каком порядке, какие разделители). В диалоге `Import Points` доступны:

| Элемент | Описание |
|---------|----------|
| Preview | предпросмотр строк файла до импорта |
| Выбор point group | импортируемые точки попадают в указанную группу точек |
| Elevation adjustment | корректировка отметок при импорте |
| Coordinate transformation | преобразование координат при импорте |

Мастер `ImportSurveyData` (команда `ImportSurveyData`) объединяет источники импорта съёмочных данных:

| Источник | Что импортируется |
|----------|-------------------|
| Field Book File | полевой журнал |
| LandXML File | LandXML-файл |
| Point File | каталог точек |
| Points From Drawing | точки из чертежа |

Команды миграции данных из старых проектов: `ImportLDTdata`, `ConvertLDTPoints`, `ImportPoints`.

Ограничение: максимальный номер точки — 4 294 967 295.

> Важно (сверено с документацией Autodesk, Import Points): при импорте единицы измерения конвертируются автоматически, а система координат — нет. Если каталог в одной системе координат, а чертёж в другой, transformations нужно настраивать осознанно.

## Формат точки (point file format) и Excel

Каталог точек из Excel сохраняется как CSV **без строки заголовков** (рекомендация Autodesk Support): каждая строка — точка, поля в порядке, описанном в point file format.

Пример строки каталога (имя точки, X, Y, отметка, код):

```text
P-001,1420.12,1180.45,150.25,Существующий
```

> TODO: проверить по официальной документации путь создания и редактирования point file format.

## LandXML: импорт и экспорт

Команды: `LandXMLIn` (импорт) и `LandXMLOut` (экспорт).

| Путь | Действие |
|------|----------|
| Лента | `Insert` → `Import` → `LandXML` / `Output` → Export panel → `Export To LandXML` |
| Prospector | ПКМ по поверхности → `Export LandXML` |

Диалог `Export To LandXML`:

| Элемент | Описание |
|---------|----------|
| Data tree | дерево данных с чекбоксами (tri-state): что экспортировать |
| Specify LandXML Version | версия схемы: 1.0, 1.1 или 1.2 |
| Pick From Drawing | выбор объектов кликом по чертежу; при вызове из дерева Prospector недоступен |

Настройки экспорта поверхности (вкладку Export диалога LandXML Settings):

| Параметр | Значения | Описание |
|----------|----------|----------|
| Surface Data | Points Only / Points and Faces | только точки либо точки с гранями (треугольниками) |
| Breaklines | — | экспортируются автоматически в составе данных поверхности |
| Watersheds | On/Off | экспорт водосборных областей |

Отображение данных при импорте LandXML:

| Раздел LandXML | Что создаётся в Civil 3D |
|----------------|--------------------------|
| CgPoints | COGO-точки |
| Surfaces / Breaklines | feature lines или 3D-полилинии на слой `_Breaklines` |
| Surfaces / Contours | 3D-полилинии на слой `_Contours` |
| Surfaces / DataPnts | группа точек `_DataPoints` |
| TIN / GRID | поверхности |
| Alignments, Profiles, Parcels, PipeNetworks | соответствующие объекты чертежа |

> Важно (сверено с документацией Autodesk, About LandXML Import and Export): координаты в LandXML записаны в порядке Northing, Easting, Elevation (Y, X, Z). При ручном чтении файла не путайте X и Y. Единицы при импорте конвертируются автоматически, система координат — нет.

LandXML — штатный способ переноса поверхности между чертежами: `LandXMLOut` в одном чертеже → `LandXMLIn` в другом (описание — в статье Autodesk Support «How to copy a surface between drawings in Civil 3D»).

## Обмен с КРЕДО ДАТ

ТИМ КРЕДО ДАТ — программный комплекс обработки результатов полевых съёмок (электронные тахеометры, цифровые нивелиры, ГНСС). Обмен с Civil 3D строится через каталоги точек, LandXML и DXF/DWG.

Что импортирует ТИМ КРЕДО ДАТ (по руководству пользователя, версия 2026.1):

| Источник | Форматы |
|----------|---------|
| Файлы электронных тахеометров | плагины-модули: Sokkia (SDR2x/3x), Nikon (RDF/TXT), Geodimeter (ARE/JOB/IN), Leica (GRE/GSI/IDEX), Topcon (TXT/DL), Trimble (DAT/TXT/JXL/M5), FOIF (TXT), KOLIDA/VEGA (KTS), PENTAX (DC1/AUX/CSV/TXT), ELTA (DAT/TXT), УОМЗ (TXT/RSV), Hexagon (LandXML) |
| Файлы цифровых нивелиров | Leica (GSI/RAW/TXT/XML), Trimble (DAT/M5), Sokkia (SDR2x/3x), Topcon (TXT/DL), South DL202 (GTS7) |
| Результаты постобработки ГНСС | проекты ТИМ КРЕДО ГНСС (файлы формата GNSS) |
| Матрицы высот | SRTM ASCII, GeoTIFF, MTW 2000, TXT, PHOTOMOD |
| TopoXML | собственный открытый формат КРЕДО |
| DXF/DWG | чертежи AutoCAD |
| Произвольные текстовые файлы | «Импорт точек по шаблону» — настраиваемые пользователем шаблоны |

Пути меню: `Файл` → `Импорт` → `Файлы электронных тахеометров` / `Файлы цифровых нивелиров` / `Импорт точек по шаблону` / `Импорт TopoXML`.

Плагины импорта скачиваются с сайта компании: `credo-dialogue.ru/tsentr-zagruzki/moduli-importa.html` (подходят для КРЕДО ДАТ 5.3–5.4, ТОПОГРАФ 2.9–3.0, ТИМ КРЕДО ДАТ и др.).

LandXML в экосистеме ТИМ КРЕДО: данные из файлов LandXML могут импортироваться в ТИМ КРЕДО — передаются точки, поверхности и трассы (справка help.credo-dialogue.ru).

Типовой набор форматов обмена ТИМ КРЕДО (импорт/экспорт, credo-dialogue.ru):

| Направление | Форматы |
|-------------|---------|
| Импорт | DXF/DWG, IFC/OBJ/3DS, растры, LAS, CXYZ, LandXML, TopoXML, MIF/MID, TXF/SXF, SHP/DBF, XML (кадастр) |
| Экспорт | DXF/DWG, IFC/OBJ/3DS, CXYZ, LandXML, KML/KMZ, MIF/MID, TXF/SXF, XML (кадастр, сметные комплексы) |

Практическое правило КРЕДО ДАТ: имена пунктов планово-высотного обоснования (ПВО) и переходных точек должны быть уникальными — различайте пикеты тахеометрии (ТТ) и пункты ПВО при съёмке.

## Воркфлоу: «точечный каталог → поверхность → объёмы»

**Программа:** [КРЕДО ДАТ] → [Excel] → [Civil 3D] · **Время:** 1–2 часа на участок

1. **[КРЕДО ДАТ]** Обработайте полевые измерения; выгрузите каталог координат точек из проекта (текстовый формат типа CXYZ или CSV).
2. **[Excel]** Проверьте каталог: уникальность имён точек, координаты в метрах; приведите раскладку к CSV без строки заголовков (столбцы: имя, X, Y, отметка, код).
3. **[Civil 3D]** `Insert` → `Import` → `Points from File`: укажите point file format, проверьте Preview, выберите группу точек для импорта.
4. **[Civil 3D]** `Home` → `Create Ground Data` → `Surfaces` → `Create Surface`: тип `Triangulation Surface`, слой, имя.
5. **[Civil 3D]** В свойствах поверхности (`Definition`) загрузите данные в рекомендованном порядке: breaklines (бровки, переломные линии) → группа точек → outer boundary по границе участка.
6. **[Civil 3D]** Перестройте поверхность (`RebuildSurface`); задайте стиль с нужным интервалом изолиний.
7. **[Civil 3D]** Подготовьте проектную поверхность (или отметку/коридор) для сравнения.
8. **[Civil 3D]** Объёмы: `Analyze` → Volumes Dashboard (сравнение двух поверхностей) либо `COMPUTEMATERIALS` с `Data Type = Surface`; задайте Cut/Fill Factor.
9. **[Civil 3D]** Оформите результат: `AddTotalVolumeTable` / `AddMaterialVolumeTable` в чертёж, XML-отчёт через `GenerateQuantitiesReport`.

### Результат и проверка

- Число точек в импортированной группе = числу строк каталога.
- Контрольная отметка (Inquiry по точке каталога) совпадает с каталогом до 0.01 м.
- Поверхность не выходит за outer boundary; изолинии читаемы.
- В таблицах объёмов указан диапазон станций/область расчёта; коэффициенты разрыхления/уплотнения заданы осознанно.
- XML-отчёт содержит те же цифры, что и таблицы чертежа.

## Источники

- Autodesk Help: Import Points, point file format, ImportSurveyData, ImportLDTdata/ConvertLDTPoints/ImportPoints — help.autodesk.com (Civil 3D User Guide 2025–2027)
- Autodesk Help: LandXMLIn, LandXMLOut, Export To LandXML Dialog Box, About LandXML Import and Export, LandXML Settings (Export tab) — help.autodesk.com
- Autodesk Support: How to copy a surface between drawings in Civil 3D; импорт точек из Excel в CSV — autodesk.com/support
- ТИМ КРЕДО ДАТ: Руководство пользователя для начинающих, версия 2026.1 — download.credo-dialogue.ru/Documentation/TC/TC_dat.pdf
- КРЕДО: модули импорта данных — credo-dialogue.ru/tsentr-zagruzki/moduli-importa.html
- Справочник ТИМ КРЕДО: импорт TopoXML и LandXML — help.credo-dialogue.ru
- Обмен данными ТИМ КРЕДО (таблица форматов импорт/экспорт) — credo-dialogue.ru/tekhnologii/geodeziya.html
- Проверено: 2026-12.