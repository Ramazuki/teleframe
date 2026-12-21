import json
import unittest
from unittest.mock import patch

from app import application


class GatewayTest(unittest.TestCase):
    def request(self, **overrides):
        environ = {
            "REQUEST_METHOD": "GET", "PATH_INFO": "/api/post",
            "HTTP_ORIGIN": "https://ramazuki.github.io",
            "QUERY_STRING": "url=https%3A%2F%2Ft.me%2Framazukitg%2F22",
            **overrides,
        }
        def start_response(status, headers):
            self.status = int(status.split()[0])
            self.headers = dict(headers)
        return json.loads(b"".join(application(environ, start_response)))

    @patch("app.load")
    def test_allowed(self, load):
        load.return_value = {"username": "@ramazukitg"}
        self.assertEqual(self.request(), load.return_value)
        self.assertEqual(self.status, 200)
        self.assertEqual(self.headers["Access-Control-Allow-Origin"], "https://ramazuki.github.io")
        load.assert_called_once_with("https://t.me/ramazukitg/22")

    @patch("app.load")
    def test_reject_before_fetch(self, load):
        for args, status in [({"PATH_INFO":"/other"},404), ({"HTTP_ORIGIN":"https://other.invalid"},403),
                             ({"REQUEST_METHOD":"POST"},405), ({"QUERY_STRING":"url=file:///tmp/test"},400)]:
            self.request(**args)
            self.assertEqual(self.status,status)
        load.assert_not_called()

    @patch("app.load",side_effect=TimeoutError("private backend details"))
    def test_network_failure(self, load):
        self.assertEqual(self.request(), {"error":"network"})
        self.assertEqual(self.status,502)
