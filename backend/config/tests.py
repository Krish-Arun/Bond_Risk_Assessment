from unittest.mock import patch

from django.db import OperationalError
from django.test import SimpleTestCase


class HealthTests(SimpleTestCase):
    @patch("config.urls.connection")
    def test_health(self, db):
        url = "/api/v1/health/"
        response = self.client.get(url, HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(
            response["Access-Control-Allow-Origin"], "http://localhost:5173"
        )
        db.cursor.side_effect = OperationalError("private")
        response = self.client.get(url, HTTP_ORIGIN="https://invalid.example")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("Access-Control-Allow-Origin", response)
        self.assertNotIn(b"private", response.content)
