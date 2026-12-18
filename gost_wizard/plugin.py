# GOST component wizard для KiCad 10
# Канонический стек ActionPlugin: wx.Dialog-страницы, gettext-локализация
# (паттерн viastitcher), defaults.json рядом с плагином.
import json
import os
import sys
import pcbnew
import wx

from . import gen
from . import localization

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS_PATH = os.path.join(HERE, "defaults.json")


def load_defaults():
    try:
        with open(DEFAULTS_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"lang": "ru", "style": "gost"}


def save_defaults(d):
    with open(DEFAULTS_PATH, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


class Plugin(pcbnew.ActionPlugin):

    def defaults(self):
        self.name = "GOST component wizard"
        self.description = "Create a symbol in GOST or generic KiCad style"
        self.show_toolbar_button = True

    def Run(self):
        parent = wx.GetApp().GetTopWindow()
        with GostWizard(parent) as wiz:
            wiz.ShowModal()


class GostWizard(wx.Dialog):
    """Линейный мастер: страницы + Back/Next/Finish/Cancel, как wx.Wizard."""

    def __init__(self, parent):
        wx.Dialog.__init__(self, parent, title="GOST component wizard")
        self.defaults = load_defaults()
        self.t = localization.get(self.defaults)
        _ = self.t.gettext
        self.pages = []
        self.index = 0

        p1 = self.CreatePage()
        s1 = wx.StaticBoxSizer(wx.VERTICAL, p1, _("Component"))
        self.f_name, self.f_ref, self.f_value = self._row(p1, [
            (_("Symbol name"), "R my resistor"),
            (_("Form code (GOST 2.710-81)"), "R"),
            (_("Value"), "1к")])
        s1.Add(self._grid(p1, [
            (_("Symbol name"), self.f_name),
            (_("Form code (GOST 2.710-81)"), self.f_ref),
            (_("Value"), self.f_value)]), 1, wx.EXPAND | wx.ALL, 6)
        p1.SetSizer(s1)
        self.AddPage(p1, _("Component"))

        p2 = self.CreatePage()
        s2 = wx.StaticBoxSizer(wx.VERTICAL, p2, _("Pins"))
        self.f_pins = wx.TextCtrl(p2, value="1,A;2,K")
        s2.Add(self._grid(p2, [(_("Pins (number,name via ;)"), self.f_pins)]),
               1, wx.EXPAND | wx.ALL, 6)
        p2.SetSizer(s2)
        self.AddPage(p2, _("Pins"))

        p3 = self.CreatePage()
        s3 = wx.StaticBoxSizer(wx.VERTICAL, p3, _("Properties"))
        self.f_fp = wx.TextCtrl(p3, value="Resistor_SMD:*")
        libs = self._libs()
        self.f_out = wx.Choice(p3, choices=libs or ["(none)"])
        if libs:
            self.f_out.SetSelection(0)
        self.f_style = wx.Choice(p3, choices=[_("GOST (ESKD)"), _("KiCad (generic)")])
        self.f_style.SetSelection(0 if self.defaults.get("style", "gost") == "gost" else 1)
        self.f_lang = wx.Choice(p3, choices=["ru", "en"])
        self.f_lang.SetSelection(0 if self.defaults.get("lang", "ru") == "ru" else 1)
        s3.Add(self._grid(p3, [
            ("ki_fp_filters", self.f_fp),
            (_("Library (.kicad_sym)"), self.f_out),
            (_("Style"), self.f_style),
            (_("Language"), self.f_lang)]), 1, wx.EXPAND | wx.ALL, 6)
        p3.SetSizer(s3)
        self.AddPage(p3, _("Properties"))

        self.header = wx.StaticText(self, label="", style=wx.ALIGN_CENTRE_HORIZONTAL)
        title = wx.StaticText(self, label=_("GOST component wizard"))
        title.SetFont(self.GetFont().Bold())
        self.btn_back = wx.Button(self, wx.ID_BACKWARD, _("Back"))
        self.btn_next = wx.Button(self, wx.ID_FORWARD, _("Next"))
        self.btn_finish = wx.Button(self, wx.ID_FINISHED, _("Finish"))
        self.btn_cancel = wx.Button(self, wx.ID_CANCEL, _("Cancel"))
        self.btn_back.Bind(wx.EVT_BUTTON, lambda e: self._goto(self.index - 1))
        self.btn_next.Bind(wx.EVT_BUTTON, lambda e: self._goto(self.index + 1))
        self.btn_finish.Bind(wx.EVT_BUTTON, self._on_finish)
        self.btn_cancel.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CANCEL))
        btns = wx.BoxSizer(wx.HORIZONTAL)
        btns.AddStretchSpacer()
        for b in (self.btn_back, self.btn_next, self.btn_finish, self.btn_cancel):
            btns.Add(b, 0, wx.ALL, 4)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(title, 0, wx.ALL, 8)
        outer.Add(self.header, 0, wx.ALIGN_CENTRE_HORIZONTAL | wx.BOTTOM, 4)
        for p in self.pages:
            outer.Add(p, 1, wx.EXPAND | wx.ALL, 4)
        outer.Add(btns, 0, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self._goto(0)

    # --- helpers ---
    def _grid(self, page, rows):
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        for label, ctrl in rows:
            grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
        return grid

    def _row(self, page, rows):
        ctrls = [wx.TextCtrl(page, value=default) for _, default in rows]
        return tuple(ctrls)

    @staticmethod
    def _libs():
        """Список библиотек: KiCad-типа из sym-lib-table + сохранённая целевая."""
        import re
        if sys.platform.startswith("win"):
            base = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
        else:
            base = os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0")
        path = os.path.join(base, "sym-lib-table")
        libs = []
        if os.path.exists(path):
            libs = re.findall(r'\(uri "([^"]+\.kicad_sym)"',
                              open(path, encoding="utf-8").read())
        try:
            with open(os.path.join(base, "ds2c-shared.json"), encoding="utf-8") as fh:
                shared = json.load(fh).get("target_library", "")
        except Exception:
            shared = ""
        if shared and shared not in libs:
            libs.append(shared)
        return libs

    def CreatePage(self):
        return wx.Panel(self)

    def AddPage(self, page, heading):
        self.pages.append((page, heading))

    def _goto(self, i):
        self.index = max(0, min(i, len(self.pages) - 1))
        for n, (p, heading) in enumerate(self.pages):
            p.Show(n == self.index)
        self.header.SetLabel(self.t.gettext("Step %d of %d: %s") %
                             (self.index + 1, len(self.pages),
                              self.pages[self.index][1]))
        self.btn_back.Enable(self.index > 0)
        self.btn_next.Enable(self.index < len(self.pages) - 1)
        self.btn_finish.Enable(self.index == len(self.pages) - 1)
        self.Layout()

    # --- finish ---
    def _on_finish(self, event):
        _ = self.t.gettext
        style = "gost" if self.f_style.GetSelection() == 0 else "generic"
        lang = "ru" if self.f_lang.GetSelection() == 0 else "en"
        save_defaults({"lang": lang, "style": style})
        name = self.f_name.GetValue()
        pins = []
        for part in self.f_pins.GetValue().split(";"):
            part = part.strip()
            if not part:
                continue
            nums = part.split(",")
            pins.append((nums[0], nums[1] if len(nums) > 1 else ""))
        sel = self.f_out.GetSelection()
        out = self.f_out.GetString(sel) if sel != wx.NOT_FOUND else ""
        if out and out != "(none)":
            try:
                from ds2c import settings as shared_settings
                shared_settings.save({"target_library": out})
            except Exception:
                base = (os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
                        if sys.platform.startswith("win") else
                        os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0"))
                os.makedirs(base, exist_ok=True)
                with open(os.path.join(base, "ds2c-shared.json"), "w",
                          encoding="utf-8") as fh:
                    json.dump({"target_library": out}, fh)
        new = gen.ensure_lib(out)
        gen.append_symbol(out, gen.build_symbol(
            name, self.f_ref.GetValue(), self.f_value.GetValue(),
            pins, self.f_fp.GetValue(), style))
        _register_in_table(out)
        msg = _("Symbol «%s» -> %s") % (name, out)
        if new:
            msg += " " + _("(library created)")
        wx.MessageBox(msg, _("GOST component wizard"), parent=self)
        event.Skip()


def _lib_table_path():
    if sys.platform.startswith("win"):
        base = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0")
    return os.path.join(base, "sym-lib-table")


def _register_in_table(lib_path):
    path = _lib_table_path()
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    nick = os.path.splitext(os.path.basename(lib_path))[0]
    if f'(name "{nick}")' in text:
        return
    entry = (f'  (lib (name "{nick}")(type "KiCad")'
             f'(uri "{lib_path}")(options "")(descr ""))\n')
    text = text.rstrip()
    text = text[:-1].rstrip() + "\n" + entry + ")\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)