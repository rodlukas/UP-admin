from django.test import SimpleTestCase

from up.sentry_scrubbing import SENSITIVE_DATA_SUBSTITUTE, before_send


class SentryScrubbingTest(SimpleTestCase):
    """
    `before_send` maže citlivé klíče v celé události včetně vnořených hodnot
    (náhrada `EventScrubber(recursive=True)` ze sentry-sdk 2, viz up/sentry_scrubbing.py).
    """

    def test_scrubs_nested_frame_vars(self) -> None:
        event = {
            "exception": {
                "values": [
                    {
                        "stacktrace": {
                            "frames": [
                                {
                                    "vars": {
                                        # api/services.py
                                        "url_secret": "https://fio/TOKEN",
                                        # api/tokens.py
                                        "attrs": {"username": "ucitel", "password": "heslo"},
                                        "items": [{"Token": "x"}],
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        }
        scrubbed = before_send(event, {})
        frame_vars = scrubbed["exception"]["values"][0]["stacktrace"]["frames"][0]["vars"]
        self.assertEqual(frame_vars["url_secret"], SENSITIVE_DATA_SUBSTITUTE)
        self.assertEqual(frame_vars["attrs"]["password"], SENSITIVE_DATA_SUBSTITUTE)
        self.assertEqual(frame_vars["attrs"]["username"], "ucitel")
        # velikost pismen v klici nehraje roli
        self.assertEqual(frame_vars["items"][0]["Token"], SENSITIVE_DATA_SUBSTITUTE)

    def test_scrubs_request_and_extra(self) -> None:
        event = {
            "request": {"data": {"username": "ucitel", "password": "heslo"}},
            "extra": {"auth": "x", "detail": "ok"},
        }
        scrubbed = before_send(event, {})
        self.assertEqual(scrubbed["request"]["data"]["password"], SENSITIVE_DATA_SUBSTITUTE)
        self.assertEqual(scrubbed["extra"], {"auth": SENSITIVE_DATA_SUBSTITUTE, "detail": "ok"})
