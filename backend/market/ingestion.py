from django.db import IntegrityError, transaction
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .models import (
    Audit,
    Benchmark,
    Bond,
    Ingestion,
    Issuer,
    Source,
    Trade,
    isin_validator,
)


class Batch(s.Serializer):
    source = s.SlugRelatedField(
        slug_field="name", queryset=Source.objects.filter(status="imported")
    )
    batch = s.CharField(max_length=100)
    records = s.ListField(child=s.DictField(), min_length=1, max_length=1000)


class SecurityInput(s.ModelSerializer):
    issuer = s.CharField(max_length=150)
    sector = s.CharField(max_length=80)

    class Meta:
        model = Bond
        fields = (
            "isin",
            "name",
            "issuer",
            "sector",
            "coupon",
            "issue_date",
            "maturity",
            "face_value",
        )

    def create(self, data):
        issuer, _ = Issuer.objects.get_or_create(
            name=data.pop("issuer"), defaults={"sector": data["sector"]}
        )
        if issuer.sector != data.pop("sector"):
            raise s.ValidationError("Issuer sector mismatch")
        return Bond.objects.create(issuer=issuer, **data)


class TradeInput(s.ModelSerializer):
    isin = s.CharField(validators=[isin_validator])

    class Meta:
        model = Trade
        fields = ("isin", "date", "external_id", "ytm", "volume", "price")

    def create(self, data):
        try:
            bond = Bond.objects.get(
                isin=data.pop("isin"), source__status__in=["imported", "verified"]
            )
        except Bond.DoesNotExist:
            raise s.ValidationError("Unknown imported ISIN")
        if data["date"] > bond.maturity or (
            bond.issue_date and data["date"] < bond.issue_date
        ):
            raise s.ValidationError("Trade outside security term")
        return Trade.objects.create(bond=bond, **data)


class CurveInput(s.ModelSerializer):
    class Meta:
        model = Benchmark
        fields = ("tenor_months", "date", "ytm", "price")


class Log(s.ModelSerializer):
    class Meta:
        model = Ingestion
        fields = "__all__"


class Status(ListAPIView):
    permission_classes = [IsAdminUser]
    queryset = Ingestion.objects.order_by("-id")
    serializer_class = Log


def ingest(user, kind, source, batch, records):
    meta = dict(source=source, batch=batch, kind=kind, user=user)
    try:
        with transaction.atomic():
            log = Ingestion.objects.create(**meta, accepted=len(records))
            rows = {"bonds": SecurityInput, "trades": TradeInput, "gsec": CurveInput}[
                kind
            ](data=records, many=True)
            rows.is_valid(raise_exception=True)
            rows.save(source=source)
            Audit.objects.create(user=user, action="ingestion", resource=str(log.pk))
            return log
    except (IntegrityError, s.ValidationError) as exc:
        error = (
            "Duplicate batch, duplicate record or invalid constraint"
            if isinstance(exc, IntegrityError)
            else "Record validation failed"
        )
        Ingestion.objects.create(**meta, error=error)
        if isinstance(exc, IntegrityError):
            raise s.ValidationError(error) from exc
        raise


class Import(GenericAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = Batch
    kind = ""

    @extend_schema(responses={201: Log})
    def post(self, request):
        data = self.get_serializer(data=request.data)
        data.is_valid(raise_exception=True)
        log = ingest(request.user, self.kind, **data.validated_data)
        return Response(Log(log).data, status=201)
