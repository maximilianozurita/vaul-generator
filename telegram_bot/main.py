import logging

from telegram import Update
from telegram.ext import Application, filters

from config import settings
from plugins.vault import VaultPlugin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger(__name__)


def build_app() -> Application:
    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    allowed: filters.BaseFilter = (
        filters.User(user_id=settings.ALLOWED_USER_IDS)
        if settings.ALLOWED_USER_IDS
        else filters.ALL
    )

    vault = VaultPlugin(api_url=settings.VAULT_API_URL)
    vault.register(app, allowed)
    log.info("Plugin cargado: %s", vault.name)

    return app


def main() -> None:
    app = build_app()
    log.info("Telegram Hub iniciado.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
