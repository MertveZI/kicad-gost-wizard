# kicad-gost-wizard

KiCad-плагин «мастер компонента»: генерирует символы **в том же стиле, что и ГОСТ-библиотеки**
(JarFox-technology/GOST-kicad, KiCad-RU/kicad-symbols-gost).

## Стиль (копируется конвенций ГОСТ-библиотек)

| Элемент | Значение |
|---|---|
| Шрифт Reference/Value | `OpenGost Type B TT`, 3.5, italic, чёрный |
| Обводка графики | `stroke width 0.5`, fill none |
| `pin_names` | `(offset 0.5)` |
| Сеть выводов | 2.5 мм |
| Свойства | Reference, Value, Footprint, Datasheet, Description, ki_keywords, ki_fp_filters |
| Юнит-символ | `<name>_1_1` |

## Установка

Скопировать каталог `gost_wizard/` в каталог плагинов KiCad:

| ОС | Путь |
|---|---|
| Linux | `~/.local/share/kicad/10.0/plugins/` |
| Windows | `%LOCALAPPDATA%\kicad\10.0\plugins\` |

Перезапустить KiCad → Tools → **GOST component wizard**.

## GUI-мастер

Линейный многошаговый мастер как обычный визард: заголовок, «Шаг N из M»,
кнопки « Назад / Далее » / Готово / Отмена. Страницы:

1. **Компонент** — имя символа, код формы (ГОСТ 2.710-81: R, C, VD, VT, …), Value
2. **Выводы** — `1,A;2,K`
3. **Свойства** — `ki_fp_filters`, путь библиотеки

По «Готово»:

1. создаёт библиотеку `my_gost.kicad_sym` (header `kicad_symbol_lib`, version 20220914), если её нет;
2. добавляет символ в точном стиле ГОСТ-библиотек;
3. сам прописывает библиотеку в глобальный `sym-lib-table` (если её там ещё нет).

## CLI

```bash
python3 gost_wizard/gen.py --name "R my resistor" --ref R --value "1к" \
    --pins 1,A 2,K --fp "Resistor_SMD:*" -o ~/kicad-gost/my_gost.kicad_sym
# повторный запуск с другим --name дополняет ту же библиотеку
```

## Команды и настройки (канонический стек плагина)

- **Tools → GOST component wizard** — GUI-мастер (страницы, Назад/Далее/Готово/Отмена)
- **CLI:** `python3 gost_wizard/gen.py --name ... --ref R --style gost|generic -o lib.kicad_sym`
- **Стиль:** `gost` (OpenGost, обводка 0.5) или `generic` (шрифт KiCad Font, обводка 0.254) —
  для разработки вне ЕСКД; выбирается в диалоге или флагом `--style`
- **Библиотека** — в диалоге выбирается из списка (sym-lib-table + сохранённая
  целевая); выбор сохраняется в `ds2c-shared.json` (`target_library`), откуда его
  может взять datasheet-extracter и наоборот
- **Язык:** `defaults.json` (`lang`, `style`) рядом с плагином; override — env
  `GOST_WIZARD_LANGUAGE`; детект языка UI через `wx.GetLocale()` (паттерн viastitcher)
- **Локали:** `locale/ru`, `locale/en` (gettext `.mo`); исходники `.po` в тех же каталогах,
  компиляция — `python3 tools/compile_locale.py` (чистый Python, без msgfmt)

## Проверка

Сгенерированные библиотеки парсятся тем же парсером, что и ГОСТ-библиотеки
(проверено `sexpdata`): структура `(symbol "<name>" … (symbol "<name>_1_1" …))` идентична
библиотекам JarFox.

## Связанные репозитории

- [JarFox-technology/GOST-kicad](https://github.com/JarFox-technology/GOST-kicad) — библиотеки-источник стиля
- [KiCad-RU/kicad-symbols-gost](https://github.com/KiCad-RU/kicad-symbols-gost)
- [kicad-eskd-pipeline](https://github.com/MertveZI/kicad-eskd-pipeline) — полный пайплайн ЕСКД, где плагин используется