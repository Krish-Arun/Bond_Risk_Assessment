from datetime import timedelta
from decimal import Decimal

from django.db.models import OuterRef, Q, Subquery
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Benchmark, Bond, Rating, Source, Trade


def catalog(day=None):
    trade = Trade.objects.filter(
        bond=OuterRef("pk"), source=OuterRef("source_id")
    ).order_by("-date", "-id")
    rating = Rating.objects.filter(
        bond=OuterRef("pk"), source=OuterRef("source_id")
    ).order_by("-date", "-id")
    if day:
        trade = trade.filter(date__lte=day)
        rating = rating.filter(date__lte=day)
    return (
        Bond.objects.filter(source__status="demo")
        .select_related("source", "issuer")
        .annotate(
            rating=Subquery(rating.values("grade")[:1]),
            latest_date=Subquery(trade.values("date")[:1]),
            latest_price=Subquery(trade.values("price")[:1]),
            latest_yield=Subquery(trade.values("ytm")[:1]),
        )
        .order_by("isin")
    )


def spread(day, maturity, ytm, curve):
    if not day or ytm is None:
        return None
    term = Decimal((maturity - day).days) * 12 / 365
    for (a, x), (b, y) in zip(curve, curve[1:]):
        if a <= term <= b:
            benchmark = x + (y - x) * (term - a) / (b - a)
            return str(round((ytm - benchmark) * 100, 2))
    return None


class Provenance(s.ModelSerializer):
    status = s.CharField(source="source.status", read_only=True)
    source_name = s.CharField(source="source.name", read_only=True)
    spread_bps = s.SerializerMethodField()

    def get_spread_bps(self, obj) -> str | None:
        trade = isinstance(obj, Trade)
        day = obj.date if trade else obj.latest_date
        if not day:
            return None
        cache = self.context.setdefault("curves", {})
        key = (obj.source_id, day)
        if key not in cache:
            cache[key] = list(
                Benchmark.objects.filter(source_id=obj.source_id, date=day)
                .order_by("tenor_months")
                .values_list("tenor_months", "ytm")
            )
        return spread(
            day,
            obj.bond.maturity if trade else obj.maturity,
            obj.ytm if trade else obj.latest_yield,
            cache[key],
        )


class History(Provenance):
    class Meta:
        model = Trade
        fields = (
            "date",
            "ytm",
            "price",
            "volume",
            "spread_bps",
            "status",
            "source_name",
        )


class Security(Provenance):
    issuer = s.CharField(source="issuer.name")
    sector = s.CharField(source="issuer.sector")
    rating = s.CharField(allow_null=True)
    latest_date = s.DateField(allow_null=True)
    latest_yield = s.DecimalField(18, 6, allow_null=True)
    latest_price = s.DecimalField(18, 6, allow_null=True)

    class Meta:
        model = Bond
        fields = "__all__"


class BondFilter(filters.FilterSet):
    issuer = filters.CharFilter(field_name="issuer__name", lookup_expr="icontains")
    rating = filters.CharFilter(field_name="rating", lookup_expr="iexact")
    sector = filters.CharFilter(field_name="issuer__sector", lookup_expr="iexact")

    class Meta:
        model = Bond
        fields = {"isin": ["exact"], "maturity": ["exact", "gte", "lte"]}


class Snapshot(s.Serializer):
    as_of = s.DateField(required=False)
    start = s.DateField(required=False)
    bucket = s.ChoiceField(choices=["0-1", "1-3", "3-5", "5-10", "10+"], required=False)
    matched = s.BooleanField(default=False)


class Bonds(ReadOnlyModelViewSet):
    def get_queryset(self):
        if self.action not in ("list", "search"):
            return super().get_queryset()
        params = Snapshot(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        values = params.validated_data
        day = values.get("as_of")
        if not day:
            return super().get_queryset()
        rows = catalog(day).filter(
            maturity__gt=day,
            latest_date__gte=values.get("start", day - timedelta(days=365)),
        )
        if key := values.get("bucket"):
            low, high = {
                "0-1": (0, 1),
                "1-3": (1, 3),
                "3-5": (3, 5),
                "5-10": (5, 10),
                "10+": (10, None),
            }[key]
            rows = rows.filter(maturity__gt=day + timedelta(days=int(low * 365.25)))
            if high:
                rows = rows.filter(
                    maturity__lte=day + timedelta(days=int(high * 365.25))
                )
        if values["matched"]:
            serializer = Security(context={})
            rows = rows.filter(
                pk__in=[b.pk for b in rows if serializer.get_spread_bps(b) is not None]
            )
        return rows

    permission_classes = [AllowAny]
    serializer_class = Security
    lookup_field = "isin"
    queryset = catalog()
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = BondFilter
    search_fields = ["isin", "issuer__name", "name"]
    ordering_fields = [
        "isin",
        "coupon",
        "rating",
        "maturity",
        "latest_price",
        "latest_yield",
        "issuer__name",
    ]

    @extend_schema(parameters=[Snapshot])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=False)
    def search(self, request):
        return self.list(request)

    @extend_schema(responses=History(many=True), filters=False)
    @action(detail=True)
    def history(self, request, isin=None):
        bond = self.get_object()
        dates = DateRange(data=request.query_params)
        dates.is_valid(raise_exception=True)
        rows = (
            bond.trades.filter(source=bond.source, **dates.validated_data)
            .select_related("source", "bond")
            .order_by("-date", "-id")
        )
        return self.get_paginated_response(
            History(self.paginate_queryset(rows), many=True, context={}).data
        )

    @extend_schema(responses=Security(many=True))
    @action(detail=True)
    def similar(self, request, isin=None):
        bond = self.get_object()
        rows = (
            self.get_queryset()
            .exclude(pk=bond.pk)
            .filter(Q(issuer__sector=bond.issuer.sector) | Q(rating=bond.rating))
        )
        return self.get_paginated_response(
            self.get_serializer(self.paginate_queryset(rows), many=True).data
        )


class DateRange(s.Serializer):
    date__gte = s.DateField(required=False)
    date__lte = s.DateField(required=False)


class SourceInfo(s.ModelSerializer):
    class Meta:
        model = Source
        fields = "__all__"


class Sources(ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = SourceInfo
    queryset = Source.objects.filter(status__in=["demo", "planned"]).order_by("name")
