import os
import subprocess
from core.plugin_manager import register


@register("open_url")
class OpenURL:

    def execute(self, url, browser=""):
        if browser:
            subprocess.Popen([browser, url])
        else:
            os.startfile(url)
