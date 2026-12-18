# kicad-gost-wizard

Плагин KiCad «мастер компонента»: генерация символов и перечня элементов в стиле
ГОСТ (OpenGost Type B TT, обводка 0.5, сетка 2.5 мм) и generic-стиль KiCad.
Работает как ActionPlugin внутри KiCad и как CLI-генератор headless.

## Возможности

- **GUI-мастер** (KiCad → Tools → GOST component wizard): страницы компонента /
  выводов / свойств, кнопки как в обычном визарде
- **Стили**: `gost` (ГОСТ 2.701/2.721, OpenGost) и `generic` (шрифт KiCad Font)
- **Языки**: ru/en (gettext, паттерн viastitcher), переключение в диалоге и
  через `defaults.json` / `GOST_WIZARD_LANGUAGE`
- **CLI-генератор** `gost_wizard/gen.py`: символ + перечнь элементов без KiCad
- **Библиотека**: выбор целевой библиотеки в диалоге, запись в `ds2c-shared.json`
  (значением пользуются соседние плагины пайплайна)

## Установка

```bash
git clone https://github.com/MertveZI/kicad-gost-wizard
cp -r kicad-gost-wizard/gost_wizard ~/.local/share/kicad/10.0/plugins/
# Windows: %LOCALAPPDATA%\kicad\10.0\plugins\
# перезапустить KiCad; плагины видны в Tools
```

## Использование

```bash
# CLI: перечнь элементов из CSV в стиле ГОСТ
python3 gost_wizard/gen.py --name R --ref R --value 10k --pins 1,2 -o out.csv

# GUI: KiCad → Tools → GOST component wizard
```

## Структура

| Путь | Назначение |
|---|---|
| `gost_wizard/plugin.py` | ActionPlugin + wx-мастер |
| `gost_wizard/gen.py` | генератор символов/перечня (gost/generic) |
| `gost_wizard/localization.py` | gettext-локализация |
| `gost_wizard/locale/{ru,en}/` | каталоги локалей (.po/.mo) |
| `gost_wizard/defaults.json` | язык/стиль по умолчанию |
| `tools/compile_locale.py` | компиляция .po → .mo без msgfmt |

## Зависимости

Внешних репозиториев нет (см. [DEPENDENCIES.md](DEPENDENCIES.md)); в KiCad — wx из
сборки KiCad. Локали компилируются своим скриптом.

## Лицензия

MIT — см. [LICENSE](LICENSE).