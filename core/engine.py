import time as time_module

from core.plugin_manager import get_action, load_plugins


class Jarvicer:

    def __init__(self, on_log=None):
        self.name = "Jarvicer"
        self.on_log = on_log or print
        load_plugins()

    def log(self, message):
        self.on_log(message)

    def run_workflow(self, workflow):
        self.log(f"Сценарий: {workflow.name}")

        total = len(workflow.steps)
        for i, step in enumerate(workflow.steps, 1):
            delay = step.get("delay", 0)
            if delay:
                self.log(f"[{i}/{total}] пауза {delay} сек")
                time_module.sleep(delay)

            action_name = step["action"]
            params = {k: v for k, v in step.items() if k not in ("action", "delay")}
            self.log(f"[{i}/{total}] {action_name} {params if params else ''}".rstrip())

            try:
                action_cls = get_action(action_name)
                action_cls().execute(**params)
            except Exception as error:
                self.log(f"  -> ОШИБКА: {error}")
                return False

            self.log("  -> ок")

        self.log("Сценарий завершён")
        return True

    def start(self):
        self.log(f"{self.name} Запущен")

        while True:
            command = input(">")

            if command == "exit":
                break

            self.log(f"Команда получена: {command}")
