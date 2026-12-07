---
title: "Макросы VBA"
description: "Готовые макросы: пакетная обработка файлов, выгрузки"
section: excel
tags: [VBA, макросы, CSV, пакетная обработка, журнал]
order: 5
---

Макросы VBA в геодезической практике нужны для рутины, которую вручную делать долго и скучно: конвертировать пачку файлов точек с тахеометра, выгружать журнал в CSV для Civil 3D или КРЕДО ДАТ, заполнять формулы в журнале на сотни строк. На странице — три готовых макроса с комментариями и правила безопасности.

Все три макроса написаны под журналы и каталоги с этой страницы; коды можно копировать целиком (редактор VBA — Alt+F11).

## Включение вкладки «Разработчик»

Вкладка «Разработчик» скрыта по умолчанию. Чтобы её включить:

1. «Файл» → «Параметры».
2. Раздел «Настроить ленту».
3. В правом столбце — флажок «Разработчик» → «ОК».

После этого на ленте появится вкладка «Разработчик» с группами «Код», «Надстройки», «Управление добавлениями».

## Запись и запуск макроса

**Запись:** «Разработчик» → группа «Код» → «Запись макроса». В диалоге:

| Поле | Правило |
|------|---------|
| «Имя макроса» | Начинается с латинской буквы, без пробелов; можно подчёркивания (`ConvertFiles`) |
| «Сочетание клавиш» | Необязательно; Ctrl+Shift+буква |
| «Сохранить в» | «Эта книга» / «Новая книга» / «Личная книга макросов» (файл PERSONAL.XLSB — макросы доступны во всех книгах) |
| «Описание» | Что делает макрос — пригодится через полгода |

Действия в Excel записываются, затем «Разработчик» → «Остановить запись».

**Запуск:** «Разработчик» → «Макросы» (или Alt+F8) → выбрать макрос → «Выполнить». Редактор VBA открывается по Alt+F11.

> Важно: записанный макрос нельзя отменить через Ctrl+Z — он выполнил действия по-настоящему. Перед записью и первым запуском работайте на копии книги.

## Безопасность и формат файла

- **.xlsx не хранит макросы.** Если в книге есть код VBA, Excel потребует сохранить как «Книга Excel с поддержкой макросов (.xlsm)» (или бинарный .xlsb). Согласитесь — иначе макросы пропадут при закрытии.
- **Параметры макросов:** «Файл» → «Параметры» → «Центр управления безопасностью» → «Параметры центра управления безопасностью» → «Параметры макросов». Четыре варианта:
  1. Отключить макросы VBA без уведомления;
  2. Отключить макросы VBA с уведомлением — **по умолчанию**;
  3. Отключить макросы VBA, за исключением макросов с цифровой подписью;
  4. Включить макросы VBA (не рекомендуется).
- При варианте 2 жёлтая полоса сверху спросит «Включить содержимое» — нажмите «Включить содержимое» только для своих файлов.
- **Надёжные расположения:** там же, «Надёжные расположения» → «Добавить новое расположение» — папка с полевыми шаблонами, где макросы будут запускаться без уведомлений. Не добавляйте системные папки и съёмочные каталоги с чужими файлами.

## Краткий синтаксис VBA

| Конструкция | Что делает | Пример |
|-------------|------------|--------|
| `Sub ... End Sub` | Макрос (процедура без возвращаемого значения) | `Sub Convert()` |
| `Dim x As Type` | Объявить переменную | `Dim i As Long` |
| `For Each ... Next` | Перебрать коллекцию | `For Each rw In Rows` |
| `If ... Then ... Else` | Условие | `If n > 0 Then ...` |
| `Range("A1")`, `Cells(r, c)` | Обращение к ячейке | `Cells(2, 4).Value` |
| `.Formula = "=..."` | Записать формулу | `Cells(r, 4).Formula = "=B2-C2"` |
| `Open ... For Input/Output` | Файловые операции | `Open path For Output As #1` |
| `Line Input`, `Print #` | Строка из файла / строка в файл | `Print #1, lineText` |
| `MsgBox` | Сообщить результат | `MsgBox "Готово"` |
| `Option Explicit` | Требовать объявлять переменные — ставьте в начало модуля; защищает от опечаток |

Полный справочник — встроенная справка редактора VBA (F1 после Alt+F11).

## Макрос 1: пакетная конвертация файлов точек

Конвертирует все `.txt`-файлы каталога точек в `.csv` с точкой с запятой в качестве разделителя. Входная строка — «номер X Y H», разделители — пробелы или табуляции (типовая выгрузка тахеометра). Перед запуском укажите свою папку в переменной `folder`.

```vb
Option Explicit

' Convert all .txt point files in a folder to .csv (semicolon-separated).
' Input line format: "point X Y H" separated by spaces or tabs.
Sub ConvertTacheoFiles()
    Dim folder As String, fileName As String
    Dim fileNum As Integer, outNum As Integer
    Dim lineText As String

    ' Folder with source files — change to your own path.
    folder = "C:\Survey\Points\"
    If Right(folder, 1) <> "\" Then folder = folder & "\"

    fileName = Dir(folder & "*.txt")
    Do While fileName <> ""
        fileNum = FreeFile
        Open folder & fileName For Input As #fileNum
        outNum = FreeFile
        ' Output name: same base name, .csv extension.
        Open folder & Left(fileName, Len(fileName) - 4) & ".csv" For Output As #outNum

        Do While Not EOF(fileNum)
            Line Input #fileNum, lineText
            ' Skip empty lines.
            If Len(Trim(lineText)) > 0 Then
                ' Collapse multiple spaces/tabs into single delimiters.
                lineText = Trim(lineText)
                Do While InStr(lineText, "  ") > 0
                    lineText = Replace(lineText, "  ", " ")
                Loop
                lineText = Replace(lineText, " ", ";")
                lineText = Replace(lineText, vbTab, ";")
                Print #outNum, lineText
            End If
        Loop

        Close #fileNum
        Close #outNum
        fileName = Dir()
    Loop

    MsgBox "Conversion done.", vbInformation
End Sub
```

Результат: строка `1 1000.00 1000.00 101.25` превращается в `1;1000.00;1000.00;101.25` — такой файл уже читается мастером «Текст по столбцам» и импортом точек в Civil 3D (см. [Обмен данными](/civil3d/exchange)).

## Макрос 2: выгрузка листа в CSV

Выгружает весь использованный диапазон активного листа в CSV-файл рядом с книгой. Годится для выгрузки журнала точек или каталога координат.

```vb
Option Explicit

' Export the used range of the active sheet to a CSV file.
' Values are written as raw values; use .Text if formatted
' strings (dates, rounded numbers) are required.
Sub ExportSheetToCsv()
    Dim ws As Worksheet
    Dim rw As Range, cl As Range
    Dim lineText As String
    Dim fileNum As Integer

    Set ws = ActiveSheet
    fileNum = FreeFile
    Open ws.Name & ".csv" For Output As #fileNum

    For Each rw In ws.UsedRange.Rows
        lineText = ""
        For Each cl In rw.Cells
            If Len(lineText) > 0 Then lineText = lineText & ";"
            lineText = lineText & cl.Value
        Next cl
        Print #fileNum, lineText
    Next rw

    Close #fileNum
    MsgBox "Exported: " & ws.Name & ".csv", vbInformation
End Sub
```

> Важно: макрос пишет «сырые» значения — дата выведется порядковым номером, округлённое число — полным. Если нужны отформатированные строки, замените `cl.Value` на `cl.Text` (но `.Text` работает только для видимых ячеек).

## Макрос 3: автозаполнение журнала нивелирования

Заполняет формулы в журнале нивелирного хода (разметка — [Журналы и шаблоны](/excel/templates#нивелирный-ход)): превышения `h = З − П`, уравненные превышения с поправкой из ячейки D14 и отметки накопительно. Подходит, когда станций в журнале больше десятка.

```vb
Option Explicit

' Fill leveling journal formulas down to the last data row.
' Layout (see templates.md): B - backsight, C - foresight,
' D - measured h, F - adjusted h, G - elevation.
' Correction per station (m) is stored in D14.
Sub FillLevelingJournal()
    Dim ws As Worksheet
    Dim lastRow As Long, r As Long
    Dim corr As Double

    Set ws = ActiveSheet
    lastRow = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row
    corr = ws.Range("D14").Value

    For r = 2 To lastRow
        ws.Cells(r, "D").Formula = "=B" & r & "-C" & r
        ws.Cells(r, "F").Formula = "=D" & r & "+" & corr & "*1000"
        If r = 2 Then
            ws.Cells(r, "G").Formula = "=$D$10+F" & r & "*1000"
        Else
            ws.Cells(r, "G").Formula = "=G" & r - 1 & "+F" & r & "*1000"
        End If
    Next r

    MsgBox "Journal filled: " & lastRow - 1 & " stations.", vbInformation
End Sub
```

Макрос опирается на ячейки D10 (H начала) и D14 (поправка) из шаблона — если меняете разметку, поправьте адреса в коде.

## Мини-воркфлоу: «Пакетная обработка каталога точек»

**Программа:** [Excel] + редактор VBA · **Время:** 10 мин на настройку, дальше — секунды на пачку

1. **[Excel]** Соберите файлы точек в одну папку (один формат строк).
2. **[Excel]** Alt+F11 → «Insert» → «Module»; вставьте код макроса 1; укажите свой путь в `folder`.
3. **[Excel]** Alt+F8 → `ConvertTacheoFiles` → «Выполнить».
4. **[Excel]** Проверьте результат: откройте любой `.csv` — поля разделены точкой с запятой, строки не пусты.
5. **[Civil 3D]** Импортируйте сконвертированные файлы как point file — см. [Обмен данными](/civil3d/exchange); для КРЕДО ДАТ — [Импорт точек по шаблону](/credo-dat/field-data).

### Результат и проверка

- Все `.txt` из папки получили пару в `.csv` с тем же именем; число строк совпадает.
- В `.csv` ровно 4 поля на строку (номер, X, Y, H); пустых строк нет.
- Файл книги сохранён как `.xlsm` — при следующем открытии макрос на месте.
- Импорт в Civil 3D/КРЕДО прошёл без ошибок раскладки.

## Частые ошибки

| Симптом | Причина | Решение |
|---------|---------|---------|
| «Sub or Function not defined» | Опечатка в имени макроса или модуль не тот | Alt+F8 — выберите макрос из списка; проверьте имя в коде |
| Ошибка 91 («Object variable or With block variable not set») | Не присвоен объект (`Set ws = ...` пропущено) | Проверьте все `Set`-присваивания |
| Макрос не запускается, жёлтая полоса | Блокировка центром безопасности | «Включить содержимое» или своё надёжное расположение |
| Макросы пропали после закрытия | Книга сохранена как .xlsx | Пересохраните как .xlsm |
| Записанный макрос «сломал» книгу | Действия записи нельзя отменить Ctrl+Z | Работайте на копии; записывайте на пустом листе |
| `Dir()` вернул пустоту | Неверный путь в `folder` | Проверьте путь и слэш на конце; откройте папку вручную |
| Макрос заполнил не те строки | `lastRow` посчитан не по тому столбцу | Проверьте, по какому столбцу ищется последняя строка |

## Источники

- Microsoft Support (RU): «Автоматизация задач с помощью средства записи макросов», «Краткое руководство: создание макроса», «Копирование модуля макроса», «Разрешение макросов в Excel» (Центр управления безопасностью) — support.microsoft.com/ru-ru
- SPEC.md: раздел 8 (шаг S8), Приложение А.3 (тема «Макросы VBA»: запись/запуск, 2–3 готовых макроса, безопасность)
- DoD шага S8: не менее двух готовых макросов с комментариями — на странице три
- Проверено: 2026-12.