import time as time_module
from core.plugin_manager import register


@register("wait")
class Wait:

    def execute(self, time=1):
        seconds = float(time)
        if seconds < 0:
            raise ValueError("Время ожидания не может быть отрицательным")
        time_module.sleep(seconds)
