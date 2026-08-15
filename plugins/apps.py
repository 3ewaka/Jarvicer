import ctypes
import os
from core.plugin_manager import register


@register("open_app")
class OpenApp:

    def execute(self, path, as_admin=False):
        if as_admin:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", path, "", None, 1)
        else:
            os.startfile(path)
