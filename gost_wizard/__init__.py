try:
    from .plugin import Plugin
    Plugin().register()
except Exception:
    # headless/CI: pcbnew/wx недоступны — генераторы всё равно импортируемы
    pass