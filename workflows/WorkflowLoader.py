import json
from pathlib import Path


class Workflow:
    def __init__(self, path):
        self.path = path
        with open(path, "r", encoding="utf-8") as file:
            self.data = json.load(file)

        self.name = self.data["name"]
        self.steps = self.data["steps"]


def load_all(folder):
    workflows = []
    for file in sorted(Path(folder).glob("*.json")):
        workflows.append(Workflow(str(file)))
    return workflows
