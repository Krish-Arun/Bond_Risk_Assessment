from datetime import date, timedelta
from decimal import Decimal as D

from django.core.management.base import BaseCommand
from django.db import transaction

from market.models import Benchmark, Bond, Issuer, Rating, Source, Trade


class Command(BaseCommand):
    help = "Load reproducible synthetic records. Never imports official data."

    @transaction.atomic
    def handle(self, **options):
        src, _ = Source.objects.get_or_create(name="Synthetic market v1", status="demo")
        for name in (
            "NSE security master",
            "NSE corporate trades",
            "RBI",
            "FBIL",
            "CCIL",
            "SEBI",
            "BSE",
            "MoSPI",
        ):
            Source.objects.get_or_create(name=name, defaults={"status": "planned"})
        start = date(2024, 1, 1)
        dates = [start + timedelta(weeks=w) for w in range(105)]

        def curve(w, months):
            return D(610 + w % 19 + months // 6) / 100

        Benchmark.objects.bulk_create(
            [
                Benchmark(source=src, date=day, tenor_months=t, ytm=curve(w, t))
                for w, day in enumerate(dates)
                for t in (3, 6, 12, 24, 36, 60, 84, 120, 180, 240, 360)
            ],
            ignore_conflicts=True,
        )
        trades = []
        for i in range(160):
            sector = (
                "Banking",
                "Energy",
                "Housing",
                "Transport",
                "Power",
                "Steel",
                "IT",
                "Telecom",
            )[i % 8]
            issuer, _ = Issuer.objects.get_or_create(
                name=f"Demo {sector} {i % 32 + 1:02}", sector=sector
            )
            risk = (i * 7 + i // 32) % 10
            grade = ("AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-")[
                risk
            ]
            maturity = date(2026 + i % 15, 1 + i % 12, 15)
            coupon = D(690 + risk * 30 + i % 27) / 100
            bond, _ = Bond.objects.get_or_create(
                isin=f"INDEMO{i:06}",
                source=src,
                defaults=dict(
                    issuer=issuer,
                    name=f"{issuer.name} {coupon}% {maturity.year} Series {i + 1}",
                    coupon=coupon,
                    face_value=1000,
                    issue_date=date(2023, 1, 1),
                    maturity=maturity,
                ),
            )
            Rating.objects.get_or_create(
                bond=bond, source=src, agency="Illustrative", grade=grade, date=start
            )
            for w, day in enumerate(dates):
                if (w + i) % 11 == 0:
                    continue
                months = max(1, (maturity - day).days * 12 // 365)
                y = curve(w, months) + D(55 + 30 * risk + (w + i) % 23) / 100
                discount = (1 + y / 200) ** (-D(months) / 6)
                price = 100 * (coupon / y * (1 - discount) + discount)
                trades.append(
                    Trade(
                        source=src,
                        bond=bond,
                        external_id=f"{i}-{w}",
                        date=day,
                        ytm=y,
                        price=None if (w + i) % 41 == 0 else price,
                        volume=10 + (i * w) % 500,
                    )
                )
        Trade.objects.bulk_create(trades, ignore_conflicts=True, batch_size=1000)
        self.stdout.write(
            f"{Bond.objects.filter(source=src).count()} demo bonds, {Trade.objects.filter(source=src).count()} trades"
        )
