"""Смоук-тесты gost_wizard (pytest)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gost_wizard import gen, localization  # noqa: E402


def test_styles():
    g = gen.build_symbol("T", "R", "1", [("1", ""), ("2", "")], "", "gost")
    gen_s = gen.build_symbol("T", "R", "1", [("1", ""), ("2", "")], "", "generic")
    assert "OpenGost" in g and "(width 0.5)" in g
    assert "OpenGost" not in gen_s and "(width 0.254)" in gen_s


def test_append_symbol_balanced(tmp_path):
    lib = tmp_path / "lib.kicad_sym"
    gen.ensure_lib(str(lib))
    gen.append_symbol(str(lib), gen.build_symbol(
        "T", "R", "1", [("1", ""), ("2", "")], "", "gost"))
    gen.append_symbol(str(lib), gen.build_symbol(
        "T2", "C", "1", [("1", ""), ("2", "")], "", "generic"))
    text = lib.read_text()
    assert text.count("(") == text.count(")")
    assert text.count('\n\t(symbol "T') == 2  # top-level, юниты идут с двумя табами


def test_localization_ru_en():
    ru = localization.get({"lang": "ru"}).gettext("Component")
    en = localization.get({"lang": "en"}).gettext("Component")
    assert ru == "Компонент" and en == "Component"


def test_compile_tool(tmp_path):
    from tools import compile_locale as cl
    po = tmp_path / "gost_wizard.po"
    po.write_text('msgid ""\nmsgstr ""\n"Content-Type: text/plain; '
                  'charset=UTF-8\\n"\n\nmsgid "Pins"\nmsgstr "Выводы"\n',
                  encoding="utf-8")
    mo = tmp_path / "gost_wizard.mo"
    cl.write_mo(cl.parse_po(str(po)), str(mo))
    import gettext
    with open(mo, "rb") as fh:
        assert gettext.GNUTranslations(fh).gettext("Pins") == "Выводы"