---
title: "LISP-автоматизация AutoCAD"
description: "Основы AutoLISP и готовые сниппеты: ввод точек из файла, выгрузка координат в CSV, пакетная смена слоя"
section: autocad
tags: [lisp, автоматизация, скрипты, csv]
order: 3
---

AutoLISP — встроенный язык AutoCAD для автоматизации рутинных операций: массовый ввод точек из каталога, выгрузка координат, пакетная смена слоёв. Страница для геодезиста, который хочет автоматизировать камеральную обработку, не будучи программистом.

> AutoLISP доступен в полной версии AutoCAD; в AutoCAD LT он не поддерживается.

## Основы синтаксиса

Минимум, нужный чтобы читать и править сниппеты ниже:

| Конструкция | Пример | Смысл |
|-------------|--------|-------|
| Определение функции | `(defun c:MYCMD ( / a b) ...)` | `c:` — команда, вызывается из командной строки как `MYCMD`; после `/` — локальные переменные |
| Переменная | `(setq x 10)` | присвоить |
| Арифметика | `(+ x 1)`, `(* d (cos a))`, `(sqrt ...)`, `(atan ...)`, `(float ...)`, `(fix ...)` | числа — double; для целого — `fix`/`itoa` |
| Строки | `(strcat "a" "b")`, `(strlen s)`, `(substr s 1 3)` | конкатенация, длина, подстрока |
| Конвертация | `(atof "12.5")`, `(rtos x 2 3)`, `(itoa 10)` | строка→число; число→строка (режим 2 = десятичный, 3 знака) |
| Условие/цикл | `(if cond then else)`, `(while (...) ...)`, `(foreach item list ...)` | базовый контроль |
| Список | `(list 1 2 3)`, `(car lst)`, `(cdr lst)`, `(length lst)` | список — основа AutoLISP |
| Вывод | `(princ "текст")`, `(prin1 ...)`, `(prompt "\n...")` | в командную строку |
| Комментарий | `; текст` до конца строки | — |

### Ввод/вывод и работа с чертежом

| Функция | Что делает |
|---------|------------|
| `(getpoint "\nТочка: ")` | Запрос точки у пользователя |
| `(getdist ...)`, `(getangle ...)`, `(getcorner ...)` | Расстояние, угол, вторая точка угла |
| `(getvar "IMMODE")` / `(setvar "CLAYER" "0")` | Чтение/запись системных переменных |
| `(command "_.LINE pt1 pt2 "")` | Вызов команды AutoCAD из кода |
| `(initget 1)` + `(getpoint ...)` | Ограничить ввод (например, только с привязкой) |
| `(entsel "\nОбъект: ")` | Выбрать один объект → `(ename)`, `(entget)` |
| `(ssget)` / `(ssget "X" filter-list)` | Selection set: интерактивно или по фильтру типов |
| `(entget ename)` | Ассоциативный список dxf-групп объекта: `(assoc 8)` — слой, `(assoc 10)` — первая вершина полилинии и т.д. |
| `(entmod list)` | Записать изменения объекта |
| `(tblsearch "LAYER" "имя")` | Проверить наличие слоя в таблице слоёв |
| `(osnap pt "END")` | Привязка к точке объекта |
| `(polar pt угол dist)` | Точка на расстоянии dist под углом от pt |
| `(open "file" "r"/"w"/"a")`, `(read-line f)`, `(write-line s f)`, `(close f)` | Файловый ввод-вывод |
| `(vl-string-search "," s)`, `(vl-string-position 44 s)` | Поиск подстроки/символа (Visual LISP) |
| `(vl-load-com)` | Подключение ActiveX-расширений (для COM-автоматизации) |

## Загрузка программ и автозапуск

Сверено с документацией Autodesk (AutoCAD Customization):

| Способ | Как |
|--------|-----|
| Разовая загрузка | Команда `APPLOAD` → выбрать `.lsp`/`.fas` → Load; или в коде `(load "myscript")` |
| Startup Suite (автозагрузка) | В диалоге `APPLOAD` кнопка Startup Suite — добавить файл, он грузится при старте приложения |
| `acad.lsp` | Файл в путях поддержки; грузится **один раз при старте приложения** (управляется `ACADLSPASDOC`) |
| `acaddoc.lsp` | Грузится **с каждым открываемым чертежом** — основной способ для библиотек routines |
| `S::STARTUP` | Специальная функция в startup-файле: выполняется сразу после инициализации чертежа |
| MNL-файлы | Загружаются вместе с custom-файлом (меню/панели) |

Совет из доков: содержимое `acad.lsp`/`acaddoc.lsp` — просто список `(load "имя")`; так правки не трогают саму логику.

## Сниппет 1: ввод точек из CSV-каталога

Читает файл строк `X,Y` (запятая-разделитель, без заголовка) и ставит объекты `POINT`:

```lisp
(defun c:PTIN ( / fn f ln comma x y)
  (if (setq fn (getfiled "Выберите каталог точек" "" "csv|txt" 0))
    (progn
      (setq f (open fn "r"))
      (while (setq ln (read-line f))
        (if (> (strlen ln) 0)
          (progn
            (setq comma (vl-string-search "," ln))
            (if comma
              (progn
                (setq x (atof (substr ln 1 comma)))
                (setq y (atof (substr ln (+ comma 2))))
                (command "_.POINT" (list x y))
              )
            )
          )
        )
      )
      (close f)
      (princ "\nТочки нанесены.")
    )
  )
  (princ)
)
```

Использование: `PTIN` → выбрать файл. Перед запуском настройте стиль точек (`PTYPE`), чтобы план был читаем (см. [Координатные работы](/autocad/coords)).

## Сниппет 2: выгрузка вершин полилинии в CSV

Для всех полилиний чертежа (или выбранных — замените фильтр на `(ssget)`):

```lisp
(defun c:PLCSV ( / fn f ss i ent it x)
  (if (setq ss (ssget '((0 . "LWPOLYLINE"))))
    (progn
      (setq fn (getfiled "Сохранить CSV" "vertices" "csv" 1))
      (if fn
        (progn
          (setq f (open fn "w"))
          (write-line "X,Y" f)
          (setq i 0)
          (while (< i (sslength ss))
            (setq ent (entget (ssname ss i)))
            (foreach it ent
              (cond
                ((= 10 (car it)) (setq x (cdr it)))
                ((= 20 (car it))
                 (write-line (strcat (rtos x 2 3) "," (rtos (cdr it) 2 3)) f)
                )
              )
            )
            (setq i (1+ i))
          )
          (close f)
          (princ (strcat "\nСохранено: " fn))
        )
      )
    )
  )
  (princ)
)
```

Вершины `LWPOLYLINE` в dxf-группах идут парами `10` (X) и `20` (Y) — поэтому код печатает строку при каждой паре. Для старых полилиний (`POLYLINE` + `VERTEX`) структура другая — там координаты в `(assoc 10)` каждой вершины.

## Сниппет 3: пакетная смена слоя

Переносит все выделенные объекты на указанный слой (создаёт слой, если его нет):

```lisp
(defun c:TO_LAYER ( / lay ss i ed)
  (setq lay (getstring "\nИмя целевого слоя: "))
  (if (> (strlen lay) 0)
    (progn
      (if (not (tblsearch "LAYER" lay))
        (command "_.-LAYER" "_N" lay "")
      )
      (if (setq ss (ssget))
        (progn
          (setq i 0)
          (while (< i (sslength ss))
            (setq ed (entget (ssname ss i)))
            (entmod (subst (cons 8 lay) (assoc 8 ed) ed))
            (setq i (1+ i))
          )
          (princ (strcat "\nПеренесено объектов: " (itoa (sslength ss))))
        )
      )
    )
  )
  (princ)
)
```

Типовое применение: после импорта изысканий — разложить импортированные объекты по слоям «Точки», «Оси», «Подписи» до оформления плана.

## Отладка

| Инструмент | Для чего |
|------------|----------|
| Командная строка | Возврат функций: ввод имени функции без скобок покажет результат |
| `VLIDE` (Visual LISP Debugger) | Пошаговая отладка, точки останова |
| `(princ)` в конце `defun` | Не печатать лишнее значение в командную строку |
| Копия чертежа перед прогоном | `entmod`/`command` правят чертёж необратимо в рамках одной сессии; `UNDO` в AutoCAD не откатывает всё, что сделал LISP |

> Сниппеты выше — учебные примеры: перед боевым использованием прогоните их на копии чертежа.

## Источники

- Autodesk Help: AutoLISP Reference (функции getpoint, getdist, entsel, ssget, entget, entmod, tblsearch и др.) — help.autodesk.com, AutoCAD Customization Developer's Guide
- Autodesk Help: AutoLISP startup files (acad.lsp, acaddoc.lsp, MNL, APPLOAD Startup Suite, ACADLSPASDOC, S::STARTUP) — help.autodesk.com, GUID-FDB4038D
- Проверено: 2026-12.