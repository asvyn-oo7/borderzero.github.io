from ..engine.emissions import FACTORS

# (title, applicable routes, tCO2e saved per tonne of steel, note)
LEVERS = [
    ("Raise scrap share in the charge", ["BF-BOF", "DRI-EAF"], 0.25, "Each extra 10% scrap cuts ore-based iron production."),
    ("Recover waste heat and top-gas pressure", ["BF-BOF"], 0.08, "Feeds power back to the plant and cuts grid purchases."),
    ("Optimise pulverised coal injection", ["BF-BOF"], 0.10, "Replaces coke, lowers coking-coal use."),
    ("Switch coal-based sponge iron to gas", ["DRI-EAF"], 0.60, "Gas DRI emits far less than coal DRI."),
    ("Preheat scrap and tune the arc furnace", ["DRI-EAF", "Scrap-EAF"], 0.04, "Lower electricity and electrode use per tonne."),
]


def recommend(route, res, price=75.0, carbon_paid=0.0):
    out = []
    for title, routes, saving, note in LEVERS:
        if route in routes:
            out.append({"title": title, "note": note, "saving": saving})
    green = res["mwh_per_t"] * FACTORS["grid_ef"] * 0.8
    if green > 0.01:
        out.append({"title": "Buy renewable power (PPA or captive solar/wind)",
                    "note": "Covers about 80% of purchased electricity with zero-carbon supply.", "saving": round(green, 3)})
    for o in out:
        o["saving"] = min(o["saving"], res["see"] * 0.9)
        o["eur_full"] = round(o["saving"] * max(0, price - carbon_paid), 2)  # at 100% CBAM exposure (2034)
    return sorted(out, key=lambda o: -o["saving"])
