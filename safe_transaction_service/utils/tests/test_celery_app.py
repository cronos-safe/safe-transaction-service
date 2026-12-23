from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from celery.app.utils import filter_hidden_settings

from config.celery_app import app

MASK = "*" * 8
FAKE_PASSWORD = "fake-password"


class TestCeleryAppHiddenSettings(SimpleTestCase):
    def test_connection_urls_are_masked(self):
        conf = {
            "EVENTS_QUEUE_URL": f"amqp://fake-user:{FAKE_PASSWORD}@fake-host:5672/",
            "REDIS_URL": f"redis://:{FAKE_PASSWORD}@fake-host:6379/0",
            "ETHEREUM_NODE_URL": "https://fake-host/v1/fake-api-key",
            "CACHES": {
                "default": {
                    "BACKEND": "django_redis.cache.RedisCache",
                    "LOCATION": f"redis://:{FAKE_PASSWORD}@fake-host:6379/0",
                }
            },
        }
        censored = filter_hidden_settings(conf)
        self.assertEqual(censored["EVENTS_QUEUE_URL"], MASK)
        self.assertEqual(censored["REDIS_URL"], MASK)
        self.assertEqual(censored["ETHEREUM_NODE_URL"], MASK)
        self.assertEqual(censored["CACHES"]["default"]["LOCATION"], MASK)
        self.assertEqual(
            censored["CACHES"]["default"]["BACKEND"], "django_redis.cache.RedisCache"
        )

    def test_celery_default_masking_is_kept(self):
        censored = filter_hidden_settings({"DJANGO_SECRET_KEY": "fake-secret"})
        self.assertEqual(censored["DJANGO_SECRET_KEY"], MASK)

    def test_harmless_settings_are_not_masked(self):
        censored = filter_hidden_settings({"TIME_ZONE": "UTC"})
        self.assertEqual(censored["TIME_ZONE"], "UTC")

    def test_app_conf_table_does_not_expose_events_queue_url(self):
        events_queue_url = f"amqp://fake-user:{FAKE_PASSWORD}@fake-host:5672/"
        with mock.patch.object(settings, "EVENTS_QUEUE_URL", events_queue_url):
            self.assertEqual(app.conf.EVENTS_QUEUE_URL, events_queue_url)
            table = app.conf.table(censored=True)
        self.assertEqual(table["EVENTS_QUEUE_URL"], MASK)
        self.assertNotIn(FAKE_PASSWORD, str(table))
