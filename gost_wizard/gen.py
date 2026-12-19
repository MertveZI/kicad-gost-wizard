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
    """Один контур УГО (ГОСТ 2.743-91 черт. 1): прямоугольник, делится
    вертикальными чертами на основное и два дополнительных поля; поля
    делятся на зоны горизонтальными чертами. Выводы: у правого края поля
    (или левого, если side='left').

    fields: [(title, [[(num, pname, ptype, gfx), ...], ...zone2...], side?), ...]
    gfx: inv (кружок), dyn (динамический indicator), hyst (петля гистерезиса)
    """
    st = STYLES.get(style, STYLES["gost"])
    sw = st["width"]
    pins_xml = []
    gfx = []
    col_w, row_h = 10.0, 5.0
    x0, y0 = -30.0, 12.0
    cx = x0
    heights = []
    for spec in fields:
        title, zones = spec[0], spec[1]
        n = sum(len(z) for z in zones)
        heights.append(n * row_h + 5.0 + (len(zones) - 1) * 2.5)
    h_max = max(heights)
    # единый контур УГО
    gfx.append(f'(rectangle (start {x0} {y0}) (end {x0 + len(fields) * col_w * 2} '
               f'{y0 - h_max}) (stroke (width {sw})) (fill (type none)))')
    cx = x0
    for fi, spec in enumerate(fields):
        title, zones = spec[0], spec[1]
        side = spec[2] if len(spec) > 2 else "right"
        # вертикальная черта между полями (не на внешних краях)
        if fi:
            gfx.append(f'(polyline (pts (xy {cx} {y0}) (xy {cx} {y0 - h_max})) (stroke (width {sw})))')
        # заголовок поля — в первой строке внутри
        gfx.append(f'(text "{title}" (at {cx + col_w} {y0 - 2.5} 0) '
                   f'(effects (font (size 1.27 1.27))))')
        y = y0 - 7.0
        for zi, zone in enumerate(zones):
            if zi:
                gfx.append(f'(polyline (pts (xy {cx} {y + 2.5}) (xy {cx + col_w * 2} {y + 2.5})) (stroke (width {sw})))')
            for num, pname, ptype, pg in zone:
                ex = cx + col_w * 2 if side == "right" else cx
                pins_xml.append(f'(pin {ptype} line (at {ex} {y} {180 if side == "right" else 0}) '
                                f'(length 2.54) '
                                f'(name "{pname}" (effects (font (size 1.016 1.016)))) '
                                f'(number "{num}" (effects (font (size 1.016 1.016)))))')
                if "inv" in pg:
                    gx = ex - 1.27 if side == "right" else ex + 1.27
                    gfx.append(f'(circle (center {gx} {y}) (radius 0.508) '
                               f'(stroke (width {sw})) (fill (type none)))')
                if "dyn" in pg:
                    a = ex - 2.0 if side == "right" else ex + 2.0
                    b = ex - 1.0 if side == "right" else ex + 1.0
                    gfx.append(f'(polyline (pts (xy {a} {y - 0.8}) (xy {b} {y}) '
                               f'(xy {a} {y + 0.8})) (stroke (width {sw})))')
                if "hyst" in pg:
                    a = ex - 2.5 if side == "right" else ex + 2.5
                    b = ex - 0.5 if side == "right" else ex + 0.5
                    gfx.append(f'(polyline (pts (xy {a} {y + 1.0}) (xy {a + (b - a) / 2} {y + 1.0}) '
                               f'(xy {a + (b - a) / 2} {y - 1.0}) (xy {b} {y - 1.0})) '
                               f'(stroke (width {sw})))')
                y -= row_h
        cx += col_w * 2
    mid_x = x0 + len(fields) * col_w
    unit = (f'\t\t(symbol "{name}_0_1"\n'
            + "\n".join("      " + g for g in gfx) + "\n\t\t)\n"
            + f'\t\t(symbol "{name}_1_1"\n'
            + "\n".join("      " + p for p in pins_xml) + "\n\t\t)\n")
    head = (f'\t(symbol "{name}"\n'
            f'\t\t(pin_names (offset 0.5))\n'
            f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
            f'\t\t(property "Reference" "{ref}" (at {mid_x} {y0 + 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{name}" (at {mid_x} {y0 - h_max - 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "ki_keywords" "{ref} {name}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n')
    return head + unit + "\t)\n"


def build_gost_stack(name, ref, bands, power=None, style="gost"):
    """УГО микросхемы с группами одной функции (ГОСТ 2.743-91): группы
    стопкой (полосами) в одном контуре; внутри полосы: колонка имён слева,
    функциональный символ (T) по центру, выводы справа; доп. поле питания
    слева с зонами. gfx: inv/dyn/hyst.

    bands: [(title, [(num, pname, ptype, gfx), ...]), ...]
    power: [(num, pname, ptype), ...] или None
    """
    st = STYLES.get(style, STYLES["gost"])
    sw = st["width"]
    gfx, pins = [], []
    name_w, t_w, row_h = 12.0, 14.0, 6.0
    x0, xr = -(name_w + t_w), 0.0
    band_hs = [len(pl) * row_h + 5.0 for _, pl in bands]
    gap = 3.0
    total = sum(band_hs) + gap * (len(bands) - 1)
    y_top, y_bot = total / 2, -total / 2
    gfx.append(f'(rectangle (start {x0} {y_top}) (end {xr} {y_bot}) '
               f'(stroke (width {sw})) (fill (type none)))')
    gfx.append(f'(polyline (pts (xy {x0 + name_w} {y_top}) (xy {x0 + name_w} {y_bot})) '
               f'(stroke (width {sw})))')
    y_cur = y_top
    for bi, (title, pin_list) in enumerate(bands):
        bh = band_hs[bi]
        # функциональный символ группы (T) — по центру колонки функции
        gfx.append(f'(text "T" (at {x0 + name_w + t_w / 2} '
                   f'{y_cur - bh / 2} 0) (effects (font (size 1.27 1.27))))')
        if bi < len(bands) - 1:
            gfx.append(f'(polyline (pts (xy {x0} {y_cur - bh - gap / 2}) '
                       f'(xy {xr} {y_cur - bh - gap / 2})) (stroke (width {sw})))')
        py = y_cur - 6.0
        for num, pname, ptype, pg in pin_list:
            if ptype == "output":
                ex = xr
                pins.append(f'(pin {ptype} line (at {ex} {py} 0) (length 2.54) '
                            f'(name "{pname}" (effects (font (size 1.016 1.016)))) '
                            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
                if "inv" in pg:
                    gfx.append(f'(circle (center {ex - 1.0} {py}) (radius 0.508) '
                               f'(stroke (width {sw})) (fill (type none)))')
            else:
                ex = x0
                pins.append(f'(pin {ptype} line (at {ex} {py} 180) (length 2.54) '
                            f'(name "{pname}" (effects (font (size 1.016 1.016)))) '
                            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
                if "inv" in pg:
                    gfx.append(f'(circle (center {ex + 1.0} {py}) (radius 0.508) '
                               f'(stroke (width {sw})) (fill (type none)))')
                if "dyn" in pg:
                    gfx.append(f'(polyline (pts (xy {ex + 1.4} {py - 0.7}) '
                               f'(xy {ex + 2.2} {py}) (xy {ex + 1.4} {py + 0.7})) '
                               f'(stroke (width {sw})))')
                if "hyst" in pg:
                    gfx.append(f'(polyline (pts (xy {ex + 1.5} {py + 1.0}) '
                               f'(xy {ex + 2.5} {py + 1.0}) (xy {ex + 2.5} {py - 1.0}) '
                               f'(xy {ex + 3.5} {py - 1.0})) (stroke (width {sw})))')
            py -= row_h
        y_cur -= bh + gap
    if power:
        px0, px1 = x0 - 14.0, x0
        gfx.append(f'(rectangle (start {px0} {y_top}) (end {px1} {y_bot}) '
                   f'(stroke (width {sw})) (fill (type none)))')
        gfx.append(f'(text "Питание" (at {(px0 + px1) / 2} {y_top - 2.5} 0) '
                   f'(effects (font (size 1.27 1.27))))')
        n = len(power)
        for i, (num, pname, ptype) in enumerate(power):
            ypi = y_top - 8.0 - i * ((total - 16.0) / max(1, n - 1)) if n > 1 else 0
            pins.append(f'(pin {ptype} line (at {px0} {ypi} 180) (length 2.54) '
                        f'(name "{pname}" (effects (font (size 1.016 1.016)))) '
                        f'(number "{num}" (effects (font (size 1.016 1.016)))))')
        if n > 1:
            gfx.append(f'(polyline (pts (xy {px0} 0) (xy {px1} 0)) '
                       f'(stroke (width {sw})))')
    mid_x = (x0 + xr) / 2
    unit = (f'\t\t(symbol "{name}_0_1"\n'
            + "\n".join("      " + g for g in gfx) + "\n\t\t)\n"
            + f'\t\t(symbol "{name}_1_1"\n'
            + "\n".join("      " + p for p in pins) + "\n\t\t)\n")
    head = (f'\t(symbol "{name}"\n'
            f'\t\t(pin_names (offset 0.5))\n'
            f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
            f'\t\t(property "Reference" "{ref}" (at {mid_x} {y_top + 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{name}" (at {mid_x} {y_bot - 3} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "ki_keywords" "{ref} {name}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n')
    return head + unit + "\t)\n"


def build_gost_package(name, ref, left_zones, right_zones, style="gost",
                       m=2.5):
    """УГО микросхемы в стиле библиотек GOST (image DD2): один прямоугольник-
    корпус с вертикальными чертами колонок (имена | функция | имена);
    номера выводов СНАРУЖИ на линиях выводов; имена функций внутри колонок;
    боковые колонки делятся на зоны горизонтальными чертами; центральная
    колонка функции — по зонам (T). gfx: inv/dyn/hyst у кромки внутри.

    left_zones/right_zones: [[(num, pname, ptype, gfx), ...], [зона2...]]
    """
    st = STYLES.get(style, STYLES["gost"])
    sw = st["width"]
    gfx, pins = [], []
    pitch = 2 * m
    col_w = 5 * m
    n_left = sum(len(z) for z in left_zones)
    n_right = sum(len(z) for z in right_zones)
    n = max(n_left, n_right)
    y_top = (n - 1) * pitch / 2 + m
    y_bot = -y_top
    x0, x1 = -1.5 * col_w, 1.5 * col_w      # три колонки по 4M
    x_mid0, x_mid1 = x0 + col_w, x1 - col_w
    gfx.append(f'(rectangle (start {x0} {y_top}) (end {x1} {y_bot}) '
               f'(stroke (width {sw})) (fill (type none)))')
    gfx.append(f'(polyline (pts (xy {x_mid0} {y_top}) (xy {x_mid0} {y_bot})) '
               f'(stroke (width {sw})))')
    gfx.append(f'(polyline (pts (xy {x_mid1} {y_top}) (xy {x_mid1} {y_bot})) '
               f'(stroke (width {sw})))')

    def zone_lines(zones, side):
        y = y_top - m / 2
        counts = [len(z) for z in zones]
        for zi, cnt in enumerate(counts[:-1]):
            y -= cnt * pitch
            ex = x1 if side == "right" else x0
            mx = x_mid1 if side == "right" else x_mid0
            gfx.append(f'(polyline (pts (xy {ex} {y}) (xy {mx} {y})) '
                       f'(stroke (width {sw})))')
            y -= pitch / 2 - m / 2
        # возврат к началу для пинов: пересчитаем явно ниже

    def draw_side(zones, side):
        y = y_top - m / 2
        for zi, zone in enumerate(zones):
            if zi:
                gfx.append(f'(polyline (pts (xy {x0 if side == "left" else x_mid1} {y + pitch / 2}) '
                           f'(xy {x_mid0 if side == "left" else x1} {y + pitch / 2}) ) '
                           f'(stroke (width {sw})))')
            for num, pname, ptype, pg in zone:
                ex = x1 if side == "right" else x0
                ang = 0 if side == "right" else 180
                pins.append(f'(pin {ptype} line (at {ex} {y} {ang}) (length 2.54) '
                            f'(name "{pname}" (effects (font (size 1.27 1.27)) (hide yes))) '
                            f'(number "{num}" (effects (font (size 1.27 1.27)) (hide yes))))')
                nx = ex - 2.0 if side == "right" else ex + 2.0
                gfx.append(f'(text "{pname}" (at {nx} {y + 0.9} 0) '
                           f'(effects (font (size 2.54 2.54))))')
                ox = ex + 4.0 if side == "right" else ex - 4.0
                gfx.append(f'(text "{num}" (at {ox} {y + 0.8} 0) '
                           f'(effects (font (size 2.0 2.0))))')
                gx = ex - 0.7 * m if side == "right" else ex + 0.7 * m
                if "inv" in pg:
                    gfx.append(f'(circle (center {gx} {y}) (radius 0.508) '
                               f'(stroke (width {sw})) (fill (type none)))')
                if "dyn" in pg:
                    a = ex - 1.1 * m if side == "right" else ex + 1.1 * m
                    b = ex - 1.9 * m if side == "right" else ex + 1.9 * m
                    gfx.append(f'(polyline (pts (xy {a} {y - 0.7}) (xy {b} {y}) '
                               f'(xy {a} {y + 0.7})) (stroke (width {sw})))')
                if "hyst" in pg:
                    a = ex - 1.2 * m if side == "right" else ex + 1.2 * m
                    b = ex - 3.2 * m if side == "right" else ex + 3.2 * m
                    gfx.append(f'(polyline (pts (xy {a} {y + 1.0}) (xy {(a + b) / 2} {y + 1.0}) '
                               f'(xy {(a + b) / 2} {y - 1.0}) (xy {b} {y - 1.0})) '
                               f'(stroke (width {sw})))')
                y -= pitch
        return y

    draw_side(left_zones, "left")
    y = draw_side(right_zones, "right")
    # колонка функции: T по функциональным группам (центр зоны триггера 1
    # слева и зоны триггера 2 справа)
    def zone_centre(zones, idx):
        y = y_top - m / 2
        for zi in range(idx):
            y -= len(zones[zi]) * pitch
        cnt = len(zones[idx])
        return y - (cnt - 1) * pitch / 2
    for centre in (zone_centre(left_zones, 0),
                   zone_centre(right_zones, len(right_zones) - 1)):
        gfx.append(f'(text "T" (at {(x_mid0 + x_mid1) / 2} {centre} 0) '
                   f'(effects (font (size 1.27 1.27))))')
    unit = (f'\t\t(symbol "{name}_0_1"\n'
            + "\n".join("      " + g for g in gfx) + "\n\t\t)\n"
            + f'\t\t(symbol "{name}_1_1"\n'
            + "\n".join("      " + p for p in pins) + "\n\t\t)\n")
    head = (f'\t(symbol "{name}"\n'
            f'\t\t(pin_names (offset 0.5))\n'
            f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
            f'\t\t(property "Reference" "{ref}" (at 0 {y_top + m} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Value" "{name}" (at 0 {y_bot - m} 0) '
            f'(effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'\t\t(property "ki_keywords" "{ref} {name}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n')
    return head + unit + "\t)\n"
