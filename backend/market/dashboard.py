from collections import Counter, defaultdict
from datetime import timedelta
from statistics import mean
from django.db.models import Max
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from .catalog import catalog, spread
from .models import Trade, Benchmark


class Period(s.Serializer):
    start = s.DateField(required=False)
    end = s.DateField(required=False)
    isin = s.CharField(required=False, max_length=12)

    def validate(self, data):
        if "start" in data and "end" in data and data["start"] > data["end"]:
            raise s.ValidationError("Start must not follow end")
        return data


def summarize(kind, start=None, end=None, isin=None):
    observations = Benchmark.objects.filter(source__status="demo")
    if end:
        observations = observations.filter(date__lte=end)
    if start:
        observations = observations.filter(date__gte=start)
    day = observations.aggregate(last=Max("date"))["last"]
    result = {"status": "demo", "as_of": day, "data": []}
    if not day:
        return result
    if kind == "yield-curve":
        result["data"] = list(
            observations.filter(date=day)
            .order_by("tenor_months")
            .values("tenor_months", "ytm", "source__name")
        )
        return result
    start = start or day - timedelta(days=365)
    curves = defaultdict(list)
    for src, d, t, y in (
        observations.filter(date__gte=start)
        .order_by("tenor_months")
        .values_list("source_id", "date", "tenor_months", "ytm")
    ):
        curves[src, d].append((t, y))
    trades = Trade.objects.filter(
        source__status="demo", bond__source__status="demo", date__range=(start, day)
    )
    if isin:
        trades = trades.filter(bond__isin=isin)
    if kind == "spread-trends":
        values = defaultdict(list)
        for src, d, m, y in trades.values_list(
            "source_id", "date", "bond__maturity", "ytm"
        ):
            v = spread(d, m, y, curves[src, d])
            if v is not None:
                values[d].append(float(v))
        result["data"] = [
            {
                "date": d,
                "spread_bps": round(mean(values[d]), 2),
                "observations": len(values[d]),
            }
            for d in sorted(values)
        ]
        return result
    bonds = catalog(day).filter(maturity__gt=day, latest_date__gte=start)
    if isin:
        bonds = bonds.filter(isin=isin)
    rows = list(bonds)
    ratings = Counter(b.rating or "Unrated" for b in rows)
    if kind == "rating-distribution":
        result["data"] = ratings
    elif kind == "maturity-distribution":

        def bucket(b):
            years = (b.maturity - day).days / 365.25
            return next(
                label
                for limit, label in (
                    (1, "0-1"),
                    (3, "1-3"),
                    (5, "3-5"),
                    (10, "5-10"),
                    (float("inf"), "10+"),
                )
                if years <= limit
            )

        result["data"] = Counter(map(bucket, rows))
    else:
        values = [
            spread(
                b.latest_date,
                b.maturity,
                b.latest_yield,
                curves[b.source_id, b.latest_date],
            )
            for b in rows
        ]
        spreads = [float(v) for v in values if v is not None]
        result["data"] = {
            "total_bonds": len(rows),
            "average_yield": round(mean(b.latest_yield for b in rows), 4)
            if rows
            else None,
            "average_spread_bps": round(mean(spreads), 2) if spreads else None,
            "spread_count": len(spreads),
            "ratings": ratings,
        }
    return result


class Dashboard(APIView):
    permission_classes = [AllowAny]
    kind = ""

    @extend_schema(parameters=[Period], responses={200: dict})
    def get(self, request):
        period = Period(data=request.query_params)
        period.is_valid(raise_exception=True)
        return Response(summarize(self.kind, **period.validated_data))
