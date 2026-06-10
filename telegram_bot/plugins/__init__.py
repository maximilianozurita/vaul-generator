from abc import ABC, abstractmethod
from telegram.ext import Application, filters


class BotPlugin(ABC):
    """
    Base class for all hub plugins.

    Each plugin owns a set of Telegram commands and handlers.
    Plugins are stateless: any persistent state lives in their backend service.

    To add a new project:
      1. Create plugins/<name>.py implementing BotPlugin
      2. Instantiate it in main.py and add to PLUGINS list
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier used in logs."""

    @abstractmethod
    def register(self, app: Application, allowed: filters.BaseFilter) -> None:
        """
        Register handlers with the PTB Application.

        `allowed` is a User filter that restricts all handlers to authorized users.
        Every CommandHandler and MessageHandler must include it.
        """
