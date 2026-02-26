import importlib
import json
from logging import getLogger
from pathlib import Path

logger = getLogger(__name__)


class StageStrategyManager:
    """Loads collector and pusher strategies from plugins.json (Strategy + Plugin Pattern)."""

    def __init__(self) -> None:
        config_path = Path(__file__).parent / "strategies" / "plugins.json"
        self.config = self._load_config(config_path)

    @staticmethod
    def _load_config(path: Path) -> dict:
        with open(path) as f:
            return json.load(f)

    def load_strategies(self, strategy_name: str) -> list:
        """Dynamically load strategy instances by group name."""
        strategies = []
        for entry in self.config.get(strategy_name, []):
            module = importlib.import_module(entry["module"])
            if "class" in entry:
                cls = getattr(module, entry["class"])
                args = entry.get("args", [])
                kwargs = entry.get("kwargs", {})
                strategies.append(cls(*args, **kwargs))
            elif "function" in entry:
                strategies.append(getattr(module, entry["function"]))
        return strategies
