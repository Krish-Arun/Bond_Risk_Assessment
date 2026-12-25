from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase

from .catalog import spread
from .models import Benchmark, Bond, Ingestion, Source, Trade


class Accounts(APITestCase):
    def test_session(self):
        client = APIClient(enforce_csrf_checks=True)
        url = "/api/v1/auth/"
        payload = {
            "username": "reader",
            "password": "Test-password-73!!",
            "is_staff": True,
        }
        self.assertEqual(client.post(url + "register/", payload).status_code, 201)
        self.assertEqual(client.post(url + "login/", payload).status_code, 403)
        client.credentials(
            HTTP_X_CSRFTOKEN=client.get(url + "csrf/").json()["csrfToken"]
        )
        pair = client.post(url + "login/", payload).json()
        self.assertNotIn("refresh", pair)
        old = client.cookies["refresh"].value
        self.assertTrue(client.cookies["refresh"]["httponly"])
        self.assertEqual(
            client.get(
                url + "me/", HTTP_AUTHORIZATION="Bearer " + pair["access"]
            ).json()["role"],
            "investor",
        )
        self.assertEqual(client.post(url + "refresh/").status_code, 200)
        current = client.cookies["refresh"].value
        self.assertNotEqual(old, current)
        self.assertEqual(client.post(url + "logout/").status_code, 204)
        for token in (old, current):
            client.cookies["refresh"] = token
            self.assertGreaterEqual(client.post(url + "refresh/").status_code, 400)


class Imports(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("importer")
        Source.objects.create(name="sample", status="imported")
        self.url = "/api/v1/ingestion/"
        self.row = dict(
            isin="INTEST000001",
            name="Test",
            issuer="Sample",
            sector="Energy",
            coupon=7,
            face_value=100,
            maturity="2030-01-01",
        )

    def send(self, kind, rows, batch="one"):
        return self.client.post(
            self.url + kind + "/",
            dict(source="sample", batch=batch, records=rows),
            format="json",
        )

    def test_permissions(self):
        self.assertEqual(self.client.get(self.url + "status/").status_code, 401)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.send("bonds", [self.row]).status_code, 403)

    def test_batches(self):
        self.user.is_staff = True
        self.client.force_authenticate(self.user)
        self.assertEqual(self.send("bonds", [self.row]).status_code, 201)
        self.assertEqual(self.send("bonds", [self.row]).status_code, 400)
        row = dict(isin=self.row["isin"], date="2025-01-01", ytm=7, external_id="a")
        self.assertEqual(self.send("trades", [row, row]).status_code, 400)
        self.assertEqual(Trade.objects.count(), 0)
        self.assertEqual(
            self.send("trades", [row, dict(row, external_id="b")]).status_code, 201
        )
        self.assertEqual(
            self.send(
                "gsec", [dict(date=row["date"], tenor_months=60, ytm=6)]
            ).status_code,
            201,
        )
        self.assertEqual(Ingestion.objects.exclude(error="").count(), 2)
        self.assertEqual(self.client.get("/api/v1/bonds/").json()["count"], 0)


class Catalog(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")

    def test_catalog(self):
        url = "/api/v1/bonds/"
        rows = self.client.get(
            url
            + "search/?search=DEMO&issuer=Banking&rating=AAA&maturity__gte=2026-01-01"
        ).json()["results"]
        self.assertTrue(rows)
        self.assertEqual(rows[0]["status"], "demo")
        self.assertEqual(len(self.client.get(url + "?page=2").json()["results"]), 25)
        detail = url + rows[0]["isin"] + "/"
        for suffix in ("", "history/", "similar/"):
            self.assertEqual(self.client.get(detail + suffix).status_code, 200)
        self.assertEqual(self.client.get(url + "?maturity=invalid").status_code, 400)

    def test_seed(self):
        call_command("seed_demo")
        self.assertEqual(
            (Bond.objects.count(), Trade.objects.count(), Benchmark.objects.count()),
            (160, 15275, 1155),
        )

    def test_spread(self):
        self.assertEqual(
            spread(
                date(2025, 1, 1),
                date(2026, 1, 1),
                Decimal("8.5"),
                [(6, Decimal(6)), (18, Decimal(8))],
            ),
            "150.00",
        )

    def test_overview(self):
        root = "/api/v1/dashboard/"
        for kind in (
            "overview",
            "yield-curve",
            "spread-trends",
            "rating-distribution",
            "maturity-distribution",
        ):
            response = self.client.get(root + kind + "/?end=2025-06-30")
            self.assertEqual(response.json()["as_of"], "2025-06-30")
            self.assertTrue(response.json()["data"])
        self.assertEqual(
            self.client.get(
                root + "overview/?start=2026-01-01&end=2025-01-01"
            ).status_code,
            400,
        )
        self.assertEqual(self.client.get("/api/v1/docs/").status_code, 200)

    def test_snapshot_drilldowns(self):
        base = "/api/v1/bonds/?as_of=2025-12-29"
        self.assertEqual(self.client.get(base + "&matched=true").json()["count"], 157)
        for key, count in (
            self.client.get("/api/v1/dashboard/maturity-distribution/")
            .json()["data"]
            .items()
        ):
            self.assertEqual(
                self.client.get(base + "&bucket=" + key.replace("+", "%2B")).json()[
                    "count"
                ],
                count,
            )
