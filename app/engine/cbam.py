from .emissions import FACTORS


def cost_per_tonne(see, year, price, carbon_paid=0.0, f=FACTORS):
    """Simplified CBAM cost, EUR per tonne of steel:
    SEE x chargeable share (free-allocation phase-out) x (EU ETS price - carbon price paid at origin)."""
    frac = f["cbam_factor"][str(year)]
    return see * frac * max(0.0, price - carbon_paid)


def forecast(see, tonnes, carbon_paid=0.0, f=FACTORS):
    rows = []
    for i, year in enumerate(sorted(f["cbam_factor"])):
        row = {"year": year, "share": f["cbam_factor"][year]}
        for name, (p0, g) in f["ets"].items():
            price = p0 * (1 + g) ** i
            c = cost_per_tonne(see, year, price, carbon_paid, f)
            row[name] = round(c, 2)
            row[name + "_batch"] = round(c * tonnes, 0)
        rows.append(row)
    return rows
