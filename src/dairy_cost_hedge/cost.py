"""Raw-material cost of private-label dairy lines and what a hedge does to it.

Pack sizes and volumes are illustrative assumptions, stated in the README; only the
prices and the hedge statistics come from data.
"""

from __future__ import annotations

from dataclasses import dataclass

TONNE_G = 1_000_000


@dataclass(frozen=True)
class Line:
    name: str
    pack_g: float              # commodity content per pack, grams
    packs_per_month: float     # assumed volume
    commodity: str             # which wholesale price drives it

    @property
    def tonnes_per_month(self) -> float:
        return self.pack_g * self.packs_per_month / TONNE_G

    def cost_per_pack(self, price_gbp_t: float) -> float:
        return price_gbp_t * self.pack_g / TONNE_G


def scenario(line: Line, price_gbp_t: float, shocks=(-0.2, -0.1, 0.0, 0.1, 0.2)) -> list[dict]:
    """Cost per pack and per month under percentage moves in the wholesale price."""
    out = []
    for s in shocks:
        p = price_gbp_t * (1 + s)
        out.append({
            "shock": s,
            "price_gbp_t": p,
            "cost_per_pack": line.cost_per_pack(p),
            "monthly_cost_gbp": p * line.tonnes_per_month,
            "change_vs_base_gbp": (p - price_gbp_t) * line.tonnes_per_month,
        })
    return out


def monthly_cost_risk(line: Line, rms_unhedged_gbp_t: float, rms_hedged_gbp_t: float) -> dict:
    """Typical one-month swing in the line's raw-material bill, before and after hedging."""
    t = line.tonnes_per_month
    return {
        "tonnes_per_month": t,
        "unhedged_gbp": rms_unhedged_gbp_t * t,
        "hedged_gbp": rms_hedged_gbp_t * t,
        "reduction_gbp": (rms_unhedged_gbp_t - rms_hedged_gbp_t) * t,
    }


def hedge_lots(line: Line, ratio: float, coverage: float, lot_tonnes: float = 5.0) -> int:
    """Futures lots for one delivery month: exposure x coverage x hedge ratio / lot size.

    EEX butter and SMP futures are 5 tonnes per lot.
    """
    return round(line.tonnes_per_month * coverage * ratio / lot_tonnes)
