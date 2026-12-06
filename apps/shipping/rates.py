"""Courier rate calculators (sandbox rate cards, not live API integrations)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from apps.core.exceptions import DomainError
from apps.core.money import ZERO, percent_of, quantize

from .zones import Zone


@dataclass(frozen=True)
class ShippingQuote:
    courier: str
    zone: Zone
    fee: Decimal
    cod_fee: Decimal
    eta_days: int

    @property
    def total(self) -> Decimal:
        return quantize(self.fee + self.cod_fee)


class RateCalculator(Protocol):
    code: str
    label: str

    def quote(self, zone: Zone, weight_grams: int, cod_amount: Decimal = ZERO) -> ShippingQuote: ...


@dataclass(frozen=True)
class _RateCard:
    base_fee: dict[Zone, Decimal]
    per_extra_kg: dict[Zone, Decimal]
    eta_days: dict[Zone, int]
    cod_rate: Decimal
    included_grams: int = 1000


class _CardCalculator:
    code = ""
    label = ""
    card: _RateCard

    def quote(self, zone: Zone, weight_grams: int, cod_amount: Decimal = ZERO) -> ShippingQuote:
        if weight_grams <= 0:
            raise DomainError("Parcel weight must be positive.")
        extra_grams = max(0, weight_grams - self.card.included_grams)
        extra_kg = math.ceil(extra_grams / 1000)
        fee = self.card.base_fee[zone] + self.card.per_extra_kg[zone] * extra_kg
        cod_fee = percent_of(cod_amount, self.card.cod_rate) if cod_amount > 0 else ZERO
        return ShippingQuote(
            courier=self.code,
            zone=zone,
            fee=quantize(fee),
            cod_fee=cod_fee,
            eta_days=self.card.eta_days[zone],
        )


class StandardRateCalculator(_CardCalculator):
    code = "standard"
    label = "Standard Delivery"
    card = _RateCard(
        base_fee={Zone.INSIDE_DHAKA: Decimal("250"), Zone.OUTSIDE_DHAKA: Decimal("400")},
        per_extra_kg={Zone.INSIDE_DHAKA: Decimal("50"), Zone.OUTSIDE_DHAKA: Decimal("50")},
        eta_days={Zone.INSIDE_DHAKA: 1, Zone.OUTSIDE_DHAKA: 3},
        cod_rate=Decimal("0.01"),
    )


class ExpressRateCalculator(_CardCalculator):
    code = "express"
    label = "Express Delivery"
    card = _RateCard(
        base_fee={Zone.INSIDE_DHAKA: Decimal("400"), Zone.OUTSIDE_DHAKA: Decimal("600")},
        per_extra_kg={Zone.INSIDE_DHAKA: Decimal("80"), Zone.OUTSIDE_DHAKA: Decimal("80")},
        eta_days={Zone.INSIDE_DHAKA: 1, Zone.OUTSIDE_DHAKA: 2},
        cod_rate=Decimal("0.01"),
    )


CALCULATORS: dict[str, RateCalculator] = {
    StandardRateCalculator.code: StandardRateCalculator(),
    ExpressRateCalculator.code: ExpressRateCalculator(),
}


def get_calculator(courier: str) -> RateCalculator:
    try:
        return CALCULATORS[courier]
    except KeyError:
        raise DomainError(
            f"Unknown courier '{courier}'.", details={"available": sorted(CALCULATORS)}
        )


def quote_all(zone: Zone, weight_grams: int, cod_amount: Decimal = ZERO) -> list[ShippingQuote]:
    quotes = [calc.quote(zone, weight_grams, cod_amount) for calc in CALCULATORS.values()]
    return sorted(quotes, key=lambda q: (q.total, q.eta_days))