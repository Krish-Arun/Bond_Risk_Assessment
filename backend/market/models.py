from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models as m

User = settings.AUTH_USER_MODEL
isin_validator = RegexValidator(
    r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$", "Expected a 12-character ISIN."
)


def amount(**kwargs):
    return m.DecimalField(max_digits=18, decimal_places=6, **kwargs)


class Source(m.Model):
    name = m.CharField(max_length=100, unique=True)
    status = m.CharField(
        max_length=16,
        choices=[(s, s) for s in ("demo", "planned", "imported", "verified")],
    )
    description = m.TextField(blank=True)
    updated = m.DateTimeField(auto_now=True)


class Issuer(m.Model):
    name = m.CharField(max_length=150, unique=True)
    sector = m.CharField(max_length=80, db_index=True)


class Bond(m.Model):
    isin = m.CharField(max_length=12, unique=True, validators=[isin_validator])
    issuer = m.ForeignKey(Issuer, m.PROTECT, related_name="bonds")
    source = m.ForeignKey(Source, m.PROTECT)
    name = m.CharField(max_length=180)
    coupon = amount(validators=[MinValueValidator(0)])
    face_value = amount(validators=[MinValueValidator(1)])
    issue_date = m.DateField(null=True, blank=True)
    maturity = m.DateField(db_index=True)

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(maturity__gt=m.F("issue_date")), name="positive_term"
            )
        ]


class Rating(m.Model):
    bond = m.ForeignKey(Bond, m.CASCADE, related_name="ratings")
    source = m.ForeignKey(Source, m.PROTECT)
    agency = m.CharField(max_length=80)
    grade = m.CharField(max_length=12, db_index=True)
    date = m.DateField(db_index=True)

    class Meta:
        unique_together = ("bond", "agency", "date")


class Trade(m.Model):
    source = m.ForeignKey(Source, m.PROTECT)
    external_id = m.CharField(max_length=100)
    bond = m.ForeignKey(Bond, m.PROTECT, related_name="trades")
    date = m.DateField(db_index=True)
    ytm = amount()
    price = amount(null=True, blank=True, validators=[MinValueValidator(0)])
    volume = m.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        unique_together = ("source", "external_id")
        indexes = [m.Index(fields=["bond", "-date", "-id"])]


class Benchmark(m.Model):
    source = m.ForeignKey(Source, m.PROTECT)
    tenor_months = m.PositiveIntegerField(validators=[MinValueValidator(1)])
    date = m.DateField(db_index=True)
    ytm = amount()
    price = amount(null=True, blank=True, validators=[MinValueValidator(0)])

    class Meta:
        unique_together = ("source", "date", "tenor_months")


class Ingestion(m.Model):
    user = m.ForeignKey(User, m.PROTECT)
    source = m.ForeignKey(Source, m.PROTECT)
    kind = m.CharField(max_length=16)
    batch = m.CharField(max_length=100)
    created = m.DateTimeField(auto_now_add=True)
    accepted = m.PositiveIntegerField(default=0)
    error = m.TextField(blank=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["source", "kind", "batch"],
                condition=m.Q(error=""),
                name="accepted_once",
            )
        ]


class Owned(m.Model):
    user = m.ForeignKey(User, m.CASCADE)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class Portfolio(Owned):
    name = m.CharField(max_length=100)
    description = m.TextField(blank=True)


class Holding(m.Model):
    portfolio = m.ForeignKey(Portfolio, m.CASCADE, related_name="holdings")
    bond = m.ForeignKey(Bond, m.PROTECT)
    quantity = m.PositiveBigIntegerField(validators=[MinValueValidator(1)])
    acquisition_price = amount(null=True)
    added = m.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("portfolio", "bond")


class Watchlist(Owned):
    name = m.CharField(max_length=100)
    bonds = m.ManyToManyField(Bond)


class Prediction(Owned):
    bond = m.ForeignKey(Bond, m.PROTECT, null=True)
    inputs = m.JSONField()
    outputs = m.JSONField()
    kind = m.CharField(max_length=30)
    status = m.CharField(max_length=30, default="simulated")
    version = m.CharField(max_length=80)


class Scenario(Owned):
    name = m.CharField(max_length=100)
    inputs = m.JSONField()
    baseline = m.JSONField()
    outputs = m.JSONField()
    version = m.CharField(max_length=80)


class Notification(Owned):
    kind = m.CharField(max_length=50)
    message = m.TextField()
    read = m.BooleanField(default=False)


class Audit(m.Model):
    user = m.ForeignKey(User, m.SET_NULL, null=True)
    action = m.CharField(max_length=100)
    resource = m.CharField(max_length=150, blank=True)
    created = m.DateTimeField(auto_now_add=True)
