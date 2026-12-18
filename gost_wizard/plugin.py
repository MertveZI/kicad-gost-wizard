# GOST component wizard для KiCad 10
# Мастер на стандартном wx.Wizard: страницы, кнопки Next/Back/Finish —
# интерфейс обычного визарда. Генерация — в стиле ГОСТ-библиотек.
import os
import sys
import pcbnew
import wx

from . import gen


class Plugin(pcbnew.ActionPlugin):

    def defaults(self):
        self.name = "GOST component wizard"
        self.description = "Create a symbol in GOST library style"
        self.show_toolbar_button = True

    def Run(self):
        parent = wx.GetApp().GetTopWindow()
        with GostWizard(parent) as wiz:
            wiz.ShowModal()

class GostWizard(wx.Dialog):
    """Линейный мастер: страницы + Back/Next/Finish/Cancel, как wx.Wizard."""

    def __init__(self, parent):
        wx.Dialog.__init__(self, parent, title="GOST component wizard")
        self.pages = []
        self.index = 0

        p1 = self.CreatePage()
        s1 = wx.StaticBoxSizer(wx.VERTICAL, p1, "Компонент")
        self.f_name, self.f_ref, self.f_value = self._row(s1, p1, [
            ("Имя символа", "R my resistor"),
            ("Код формы (ГОСТ 2.710)", "R"),
            ("Value", "1к")])
        p1.SetSizer(s1)
        self.AddPage(p1, "Компонент")

        p2 = self.CreatePage()
        s2 = wx.StaticBoxSizer(wx.VERTICAL, p2, "Выводы")
        self.f_pins = self._row_single(s2, p2, "Выводы (number,name через ;)", "1,A;2,K")
        p2.SetSizer(s2)
        self.AddPage(p2, "Выводы")

        p3 = self.CreatePage()
        s3 = wx.StaticBoxSizer(wx.VERTICAL, p3, "Свойства")
        self.f_fp, self.f_out = self._row(s3, p3, [
            ("ki_fp_filters", "Resistor_SMD:*"),
            ("Библиотека (.kicad_sym)",
             os.path.join(os.path.expanduser("~"), "kicad-gost", "my_gost.kicad_sym"))])
        p3.SetSizer(s3)
        self.AddPage(p3, "Свойства")

        self.header = wx.StaticText(self, label="", style=wx.ALIGN_CENTRE_HORIZONTAL)
        hs = wx.StaticText(self, label="GOST component wizard")
        hs.SetFont(self.GetFont().Bold())
        self.btn_back = wx.Button(self, wx.ID_BACKWARD, "« Назад")
        self.btn_next = wx.Button(self, wx.ID_FORWARD, "Далее »")
        self.btn_finish = wx.Button(self, wx.ID_FINISHED, "Готово")
        self.btn_cancel = wx.Button(self, wx.ID_CANCEL, "Отмена")
        self.btn_back.Bind(wx.EVT_BUTTON, lambda e: self._goto(self.index - 1))
        self.btn_next.Bind(wx.EVT_BUTTON, lambda e: self._goto(self.index + 1))
        self.btn_finish.Bind(wx.EVT_BUTTON, self._on_wizard_finish)
        self.btn_cancel.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CANCEL))
        btns = wx.BoxSizer(wx.HORIZONTAL)
        btns.AddStretchSpacer()
        for b in (self.btn_back, self.btn_next, self.btn_finish, self.btn_cancel):
            btns.Add(b, 0, wx.ALL, 4)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(hs, 0, wx.ALL, 8)
        outer.Add(self.header, 0, wx.ALIGN_CENTRE_HORIZONTAL | wx.BOTTOM, 4)
        for p in self.pages:
            outer.Add(p, 1, wx.EXPAND | wx.ALL, 4)
        outer.Add(btns, 0, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self._goto(0)

    def AddPage(self, page, heading):
        self.pages.append((page, heading))

    def CreatePage(self):
        return wx.Panel(self)

    def _goto(self, i):
        self.index = max(0, min(i, len(self.pages) - 1))
        for n, (p, heading) in enumerate(self.pages):
            p.Show(n == self.index)
        self.header.SetLabel(f"Шаг {self.index + 1} из {len(self.pages)}: "
                             f"{self.pages[self.index][1]}")
        self.btn_back.Enable(self.index > 0)
        self.btn_next.Enable(self.index < len(self.pages) - 1)
        self.btn_finish.Enable(self.index == len(self.pages) - 1)
        self.Layout()

    # --- helpers ---
    def _row(self, sizer, page, rows):
        fields = []
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        for label, default in rows:
            grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            tc = wx.TextCtrl(page, value=default)
            fields.append(tc)
            grid.Add(tc, 1, wx.EXPAND)
        sizer.Add(grid, 1, wx.EXPAND | wx.ALL, 6)
        return tuple(fields)

    def _row_single(self, sizer, page, label, default):
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
        tc = wx.TextCtrl(page, value=default)
        grid.Add(tc, 1, wx.EXPAND)
        sizer.Add(grid, 1, wx.EXPAND | wx.ALL, 6)
        return tc

    # --- finish ---
    def _on_wizard_finish(self, event):
        name = self.f_name.GetValue()
        ref = self.f_ref.GetValue()
        value = self.f_value.GetValue()
        fp = self.f_fp.GetValue()
        out = self.f_out.GetValue()
        pins = []
        for part in self.f_pins.GetValue().split(";"):
            part = part.strip()
            if not part:
                continue
            nums = part.split(",")
            pins.append((nums[0], nums[1] if len(nums) > 1 else ""))
        new = gen.ensure_lib(out)
        gen.append_symbol(out, gen.build_symbol(name, ref, value, pins, fp))
        _register_in_table(out)
        wx.MessageBox(f"Символ «{name}» -> {out}" +
                      (" (библиотека создана)" if new else ""),
                      "GOST wizard", parent=self)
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