"""Shot registry: maps shot ids (S00..S36) to builder functions."""
import importlib

REG = {}
for mod in ("shots_rift", "shots_fire", "chase", "cityfire", "shots_emotion", "shots_combat"):
    try:
        m = importlib.import_module(mod)
        REG.update(m.BUILDERS)
    except ModuleNotFoundError as e:
        if e.name != mod:
            raise
