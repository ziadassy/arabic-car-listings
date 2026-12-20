import io
import unittest
import urllib.error

from scraper.fetch import PoliteFetcher


class FakeResponse(io.BytesIO):
    def __init__(self, body: bytes, charset="utf-8"):
        super().__init__(body)
        self.headers = _Headers(charset)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Headers:
    def __init__(self, charset):
        self.charset = charset

    def get_content_charset(self):
        return self.charset


class TestFetcher(unittest.TestCase):
    def test_retries_on_503_then_succeeds(self):
        calls = []
        sleeps = []

        def opener(request, timeout):
            calls.append(request.get_header("User-agent"))
            if len(calls) < 3:
                raise urllib.error.HTTPError("https://x.test", 503, "busy", {}, None)
            return FakeResponse("ok".encode())

        fetcher = PoliteFetcher(opener=opener, sleep=sleeps.append, min_interval=0)
        self.assertEqual(fetcher.fetch("https://x.test/list"), "ok")
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleeps, [1, 2])

    def test_does_not_retry_404(self):
        calls = []

        def opener(request, timeout):
            calls.append(1)
            raise urllib.error.HTTPError("https://x.test", 404, "gone", {}, None)

        fetcher = PoliteFetcher(opener=opener, sleep=lambda s: None, min_interval=0)
        with self.assertRaises(urllib.error.HTTPError):
            fetcher.fetch("https://x.test/list")
        self.assertEqual(len(calls), 1)

    def test_rate_limit_sleeps_between_requests_to_one_host(self):
        sleeps = []
        now = [0.0]

        def clock():
            return now[0]

        def sleep(seconds):
            sleeps.append(seconds)
            now[0] += seconds

        def opener(request, timeout):
            now[0] += 0.1
            return FakeResponse(b"ok")

        fetcher = PoliteFetcher(opener=opener, sleep=sleep, clock=clock, min_interval=2.0)
        fetcher.fetch("https://x.test/a")
        fetcher.fetch("https://x.test/b")
        self.assertEqual(len(sleeps), 1)
        self.assertAlmostEqual(sleeps[0], 1.9, places=2)

    def test_user_agent_rotates(self):
        seen = set()

        def opener(request, timeout):
            seen.add(request.get_header("User-agent"))
            return FakeResponse(b"ok")

        fetcher = PoliteFetcher(
            opener=opener,
            sleep=lambda s: None,
            clock=lambda: 0.0,
            min_interval=0,
            user_agents=["ua-1", "ua-2"],
        )
        for _ in range(6):
            fetcher.fetch("https://x.test/a")
        self.assertEqual(seen, {"ua-1", "ua-2"})


if __name__ == "__main__":
    unittest.main()
