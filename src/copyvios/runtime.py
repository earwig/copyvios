import datetime
import logging
import os
from logging.handlers import TimedRotatingFileHandler

import toolforge_i18n
from earwigbot.bot import Bot

from . import CopyviosFlask, settings

app = CopyviosFlask(
    "copyvios",
    instance_path=os.getcwd(),
    instance_relative_config=True,
)

app.config.from_pyfile("config.py")
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = datetime.timedelta(days=365)

hand = TimedRotatingFileHandler("logs/app.log", when="midnight", backupCount=7)
hand.setLevel(logging.DEBUG)
app.logger.addHandler(hand)

bot = Bot(".earwigbot", 100)

toolforge_i18n.set_user_agent(bot.config.wiki["userAgent"])  # pyright: ignore[reportPrivateImportUsage]
i18n = toolforge_i18n.ToolforgeI18n(app, settings.interface_language_code)  # pyright: ignore[reportPrivateImportUsage]
