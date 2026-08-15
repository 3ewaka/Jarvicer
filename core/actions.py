from abc import ABC, abstractmethod

class Action:

    @abstractmethod
    def execute(self):
        pass