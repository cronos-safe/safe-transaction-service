import os
import re

from celery import Celery
from celery.app import utils as celery_utils
from celery.signals import setup_logging

# Celery masks config values (e.g. shown by Flower via the worker `conf` command)
# only when the setting name matches HIDDEN_SETTINGS. Extend it so connection URLs
# with embedded credentials (queue, Redis, nodes, cache LOCATION...) are masked too.
# Only the displayed config is affected, not the values used by the app.
celery_utils.HIDDEN_SETTINGS = re.compile(
    celery_utils.HIDDEN_SETTINGS.pattern + r"|_URL|_URI|_DSN|LOCATION|GATEWAY",
    flags=re.IGNORECASE,
)


@setup_logging.connect
def on_celery_setup_logging(**kwargs):
    """
    Use Django logging instead of celery logger
    :param kwargs:
    :return:
    """
    from logging.config import dictConfig

    from django.conf import settings

    # Patch all the code to use Celery logger (if not just logs inside tasks.py are displayed with the
    # task_id and task_name). This way every log will have the context information
    if not settings.CELERY_ALWAYS_EAGER:
        for _, logger in settings.LOGGING["loggers"].items():
            key = "handlers"
            if key in logger:
                logger[key] = ["celery_console"]
        dictConfig(settings.LOGGING)


# set the default Django settings module for the 'celery' program.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("safe_transaction_service")

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object("django.conf:settings")
# app.config_from_object("django.conf:settings", namespace="CELERY")

# Load task modules from all registered Django app configs.
app.autodiscover_tasks()
