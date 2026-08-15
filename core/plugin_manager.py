ACTIONS = {}


def register(name):
    def decorator(cls):
        ACTIONS[name] = cls
        return cls
    return decorator


def get_action(name):
    if name not in ACTIONS:
        raise KeyError(f"Неизвестное действие: {name}")
    return ACTIONS[name]


def load_plugins():
    import plugins.apps
    import plugins.system
    import plugins.browser
