#!/usr/bin/env python3
"""Генератор символа в стиле ГОСТ-библиотек (JarFox/KiCad-RU).

Стиль повторяет Library conventions: шрифт OpenGost Type B TT 3.5 italic,
обводка 0.5, pin_names offset 0.5, сетка 2.5 мм.

CLI:  python3 gen.py --name "R my resistor" --ref R --value "1к" \
        --pins 1,A 2,K [--fp "Resistor_SMD:*"] [-o my_gost.kicad_sym]
"""
import argparse

STYLES = {
    # стиль ГОСТ-библиотек (JarFox/KiCad-RU)
    "gost": dict(face="(face \"OpenGost Type B TT\")", size="3.5 3.5",
                 italic="\n\t\t\t\t\t(italic yes)", width="0.5", offset="0.5"),
    # дефолтный стиль KiCad — для разработки вне ЕСКД
    "generic": dict(face="", size="1.27 1.27", italic="", width="0.254", offset="1.016"),
}


def _font(st):
    face = f"\n\t\t\t\t\t{st['face']}" if st["face"] else ""
    italic = f"\n\t\t\t\t\t{st['italic']}" if st["italic"] else ""
    return (f"(font{face}\n\t\t\t\t\t(size {st['size']}){italic}\n\t\t\t\t)")


def _stroke(st):
    return (f"(stroke\n\t\t\t\t\t(width {st['width']})\n\t\t\t\t\t(type default)"
            f"\n\t\t\t\t\t(color 0 0 0 1)\n\t\t\t\t)")


def prop(name, value, at, hide=False, st=None):
    font = _font(st) if st else "(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)"
    hid = "\n\t\t\t\t(hide yes)" if hide else ""
    return f'\t\t(property "{name}" "{value}"\n\t\t\t(at {at})\n\t\t\t(effects\n\t\t\t\t{font}{hid}\n\t\t\t)\n\t\t)'


def pin(num, name, x, y, angle):
    return f"""(pin passive line
\t\t\t\t(at {x} {y} {angle})
\t\t\t\t(length 5)
\t\t\t\t(name "{name}"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0 0)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(number "{num}"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0 0)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)"""


def build_symbol(name, ref, value, pins, fp_filter="", style="gost"):
    name = name.replace('"', "'")  # кавычки ломают s-выражение
    pins = [(num, (pname or "").replace('"', "'")) for num, pname in pins]
    """pins: список (number, name); размещаются по 2.5 мм слева/справа."""
    st = STYLES.get(style, STYLES["gost"])
    stroke = _stroke(st)
    n = max(len(pins), 2)
    half = (n - 1) / 2.0
    top = round((half + 0.5) * 2.5, 1)
    bot = round(-(half + 0.5) * 2.5, 1)
    syms = [f'\t(symbol "{name}"',
            f"\t\t(pin_names\n\t\t\t(offset {st['offset']})\n\t\t)",
            "\t\t(exclude_from_sim no)",
            "\t\t(in_bom yes)",
            "\t\t(on_board yes)",
            prop("Reference", ref, f"0 {round(top+2.5,1)} 0", st=st),
            prop("Value", value, f"0 {round(bot-2.5,1)} 0", st=st),
            prop("Footprint", "", "0 0 0", hide=True),
            prop("Datasheet", "", "0 0 0", hide=True),
            prop("Description", "", "0 0 0", hide=True),
            prop("ki_keywords", f"{ref} {name}", "0 0 0", hide=True),
            prop("ki_fp_filters", fp_filter, "0 0 0", hide=True)]
    unit = [f'\t\t(symbol "{name}_1_1"',
            f"""\t\t\t(rectangle
\t\t\t\t(start -5 {round(top+1.25,1)})
\t\t\t\t(end 5 {round(bot-1.25,1)})
\t\t\t\t{stroke}
\t\t\t\t(fill
\t\t\t\t\t(type none)
\t\t\t\t)
\t\t\t)"""]
    y = top
    for i, (num, pname) in enumerate(pins):
        side = -1 if i % 2 == 0 else 1
        unit.append(pin(num, pname, side * 10, round(y, 1), 0 if side == -1 else 180))
        unit.append(f"""\t\t\t(polyline
\t\t\t\t(pts
\t\t\t\t\t(xy {side*10} {round(y,1)}) (xy {side*5} {round(y,1)})
\t\t\t\t)
\t\t\t\t{stroke}
\t\t\t\t(fill
\t\t\t\t\t(type none)
\t\t\t\t)
\t\t\t)""")
        y -= 2.5
    unit.append("\t\t)")
    syms += unit + ["\t)"]
    return "\n".join(syms) + "\n"


LIB_HEADER = "(kicad_symbol_lib\n\t(version 20220914)\n\t(generator \"kicad_symbol_editor\")\n"


def ensure_lib(path):
    import os
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(LIB_HEADER)
        return True
    return False


def append_symbol(path, block):
    with open(path, encoding="utf-8") as f:
        text = f.read().rstrip()
    depth = 0
    cut = None
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                cut = i  # закрывающая скобка библиотеки
    if cut is not None:
        text = text[:cut].rstrip()
    text += "\n" + block + ")\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--ref", default="R")
    ap.add_argument("--value", default="")
    ap.add_argument("--pins", nargs="*", default=["1", "2"],
                    help="пары number,name или только number")
    ap.add_argument("--fp", default="")
    ap.add_argument("--style", choices=list(STYLES), default="gost")
    ap.add_argument("-o", "--output", default="my_gost.kicad_sym")
    a = ap.parse_args()
    pins = []
    for p in a.pins:
        parts = p.split(",")
        pins.append((parts[0], parts[1] if len(parts) > 1 else ""))
    new = ensure_lib(a.output)
    append_symbol(a.output, build_symbol(a.name, a.ref, a.value, pins, a.fp, a.style))
    print(f"{'создана' if new else 'дополнена'} {a.output}: {a.name}")


if __name__ == "__main__":
    main()

def build_gost_multi(name, ref, fields, style="gost"):
    """Многопольное УГО по ГОСТ 2.743-91 (БЗ 5-94): основное поле +
    дополнительные зоны, разделённые линиями; выводы с подписями функций.

    fields: список (заголовок_поля, [(num, name, type), ...])
    """
    st = STYLES.get(style, STYLES["gost"])
    sw = st["width"]
    pins_xml = []
    gfx = []
    x0, y0 = -20.0, 12.0
    col_w, row_h = 10.0, 5.0
    cx = x0
    for title, pins in fields:
        n = len(pins)
        h = n * row_h + 4.0
        # рамка поля + заголовок
        gfx.append(f'(rectangle (start {cx} {y0}) (end {cx + col_w * 2} {y0 - h}) '
                   f'(stroke (width {sw})) (fill (type none)))')
        # ГОСТ 2.743-91 §2.1.2: обозначение функции — в первой строке поля (внутри)
        gfx.append(f'(text "{title}" (at {cx + col_w} {y0 - 2.5} 0) '
                   f'(effects (font (size 1.27 1.27))))')
        y = y0 - 7.0
        for num, pname, ptype in pins:
            pins_xml.append(f'(pin {ptype} line (at {cx + col_w * 2} {y} 180) '
                            f'(length 2.54) '
                            f'(name "{pname}" (effects (font (size 1.016 1.016)))) '
                            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
            if pname in ("R", "S"):
                gfx.append(f'(circle (center {cx + col_w * 2 - 1.27} {y}) '
                           f'(radius 0.508) (stroke (width {sw})) '
                           f'(fill (type none)))')
            y -= row_h
        cx += col_w * 2 + 4.0
    y_bot = min(y0 - (len(p) * row_h + 4.0) for _, p in fields)
    mid_x = x0 + (len(fields) * (col_w * 2) + (len(fields) - 1) * 4.0) / 2
    unit = (f'\t\t(symbol "{name}_1_1"\n'
            + "\n".join("      " + g for g in gfx) + "\n"
            + "\n".join("      " + p for p in pins_xml) + "\n\t\t)\n")
    head = (f'\t(symbol "{name}"\n'
            f'\t\t(pin_names (offset 0.5))\n'
            f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
            f'\t\t(property "Reference" "{ref}" (at {mid_x} {y0 + 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{name}" (at {mid_x} {y_bot - 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "ki_keywords" "{ref} {name}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n')
    return head + unit + "\t)\n"
