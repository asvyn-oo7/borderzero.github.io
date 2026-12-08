import io
import math
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _draw_arc_text(c: canvas.Canvas, text: str, cx: float, cy: float, radius: float,
                   center_deg: float, step_deg: float, top: bool = True):
    """Draw curved characters along a circular arc."""
    n = len(text)
    if n == 0:
        return
    start_offset = -(n - 1) / 2.0
    for idx, ch in enumerate(text):
        offset = start_offset + idx
        angle_deg = center_deg - offset * step_deg if top else center_deg + offset * step_deg
        rad = math.radians(angle_deg)
        x = cx + radius * math.cos(rad)
        y = cy + radius * math.sin(rad)
        c.saveState()
        c.translate(x, y)
        c.rotate(angle_deg - 90 if top else angle_deg + 90)
        c.drawCentredString(0, 0, ch)
        c.restoreState()


def _draw_verified_seal(c: canvas.Canvas, cx: float, cy: float, r: float, issued_date: str, rid: str):
    """Draw the circular BORDERZERO VERIFIED seal."""
    c.saveState()
    c.setFillColorRGB(0.98, 0.97, 0.95)
    c.setStrokeColorRGB(0.11, 0.60, 0.51)
    c.setLineWidth(4.2)
    c.circle(cx, cy, r, fill=1, stroke=1)

    c.setStrokeColorRGB(0.79, 0.59, 0.22)
    c.setLineWidth(1.2)
    c.circle(cx, cy, r - 4.5, fill=0, stroke=1)

    c.setStrokeColorRGB(0.14, 0.42, 0.47)
    c.setLineWidth(0.9)
    c.setDash(2.5, 2.0)
    c.circle(cx, cy, r - 7.8, fill=0, stroke=1)
    c.setDash()

    inner_r = r * 0.55
    c.setFillColorRGB(0.98, 0.97, 0.95)
    c.setStrokeColorRGB(0.14, 0.42, 0.47)
    c.setLineWidth(1.0)
    c.circle(cx, cy, inner_r, fill=1, stroke=1)

    c.setFillColorRGB(0.11, 0.37, 0.43)
    c.setFont("Helvetica-Bold", 5.8)
    _draw_arc_text(c, "BORDERZERO VERIFIED", cx, cy, r - 14.5, center_deg=90, step_deg=7.7, top=True)
    c.setFont("Helvetica-Bold", 5.4)
    _draw_arc_text(c, "EU CBAM COMPLIANCE", cx, cy, r - 16.5, center_deg=270, step_deg=7.6, top=False)

    # Checkmark
    c.setStrokeColorRGB(0.11, 0.60, 0.51)
    c.setLineWidth(3.2)
    c.setLineCap(1)
    c.setLineJoin(1)
    chk = c.beginPath()
    chk.moveTo(cx - 8.5, cy + 7.5)
    chk.lineTo(cx - 2, cy + 1)
    chk.lineTo(cx + 10.5, cy + 14)
    c.drawPath(chk, fill=0, stroke=1)

    c.setFillColorRGB(0.09, 0.22, 0.27)
    c.setFont("Helvetica-Bold", 7.2)
    c.drawCentredString(cx, cy - 8.5, "VERIFIED")

    c.setFillColorRGB(0.79, 0.59, 0.22)
    c.setFont("Helvetica-Bold", 5.5)
    c.drawCentredString(cx, cy - 16.2, issued_date)

    c.setFillColorRGB(0.37, 0.45, 0.50)
    c.setFont("Courier", 4.8)
    c.drawCentredString(cx, cy - 22.8, f"BZ-{rid}")
    c.restoreState()


def _truncate(text: str, max_len: int) -> str:
    s = str(text)
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def build(rid, payload, digest, sig, verify_url) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    M = 28
    CW = W - 2 * M

    i = payload["input"]
    r = payload["result"]
    d = payload["decision"]
    fc = payload["forecast"]
    anomalies = payload["anomalies"]
    recs = payload["recommendations"]

    tonnes = max(float(i.get("tonnes", 1)), 1e-9)
    total_co2 = float(r.get("total", 0.0))
    share_denom = max(total_co2, 1e-9)

    # Subtle page canvas background
    c.setFillColorRGB(0.975, 0.978, 0.98)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    # ── Top Dark Header Banner + Circular VERIFIED Seal on Top-Right ───────
    bh = 104
    by = H - 26 - bh
    c.setFillColorRGB(0.21, 0.21, 0.20)
    c.rect(M, by, CW, bh, fill=1, stroke=0)

    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 16.5)
    c.drawString(M + 16, by + 74, "BORDERZERO — EU CBAM EMISSION")
    c.drawString(M + 16, by + 54, "DECLARATION")

    c.setFillColorRGB(0.83, 0.67, 0.44)
    c.setFont("Helvetica", 8.8)
    c.drawString(
        M + 16,
        by + 34,
        f'Pre-Verification Estimate · Factor Set v{payload["factor_version"]} · Ed25519 Sealed',
    )

    c.setFillColorRGB(0.86, 0.89, 0.90)
    c.setFont("Courier-Bold", 8.3)
    c.drawString(M + 16, by + 16, f'CERTIFICATE ID: BZ-CBAM-{rid}   |   ISSUED: {payload["issued_at"]}')

    # Official Circular Verification Seal in Header Right
    _draw_verified_seal(c, M + CW - 58, by + bh / 2, 44, payload["issued_at"][:10], rid)

    # ── 1. Exporter Installation & Consignment Details ─────────────────────
    y = by - 22
    c.setFillColorRGB(0.11, 0.14, 0.16)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(M, y, "1. Exporter Installation & Consignment Details")

    t1_y = y - 10
    row_h1 = 27
    cols1 = [118, 165, 108, CW - 391]
    rows1 = [
        ("Indian Manufacturer", _truncate(i["company"], 28), "Production Route", i["route"]),
        ("CBAM Sector & Product", f'Iron & Steel — CN {i["product"]}', "CN Code", f'CN {i["product"]}'),
        ("Batch / Log Reference", _truncate(i["batch_id"], 26), "Declared Tonnage", f'{tonnes:,.2f} tonnes'),
        (
            "Origin Carbon Paid",
            f'EUR {i.get("carbon_paid", 0):.2f} / tCO2e',
            "Decision Status",
            f'{d["status"]} ({d["ratio"]*100:.1f}% of limit)',
        ),
    ]
    for idx, row_vals in enumerate(rows1):
        ry = t1_y - (idx + 1) * row_h1
        x = M
        for c_idx, val in enumerate(row_vals):
            w = cols1[c_idx]
            is_label = c_idx in (0, 2)
            c.setFillColorRGB(0.91, 0.92, 0.93) if is_label else c.setFillColorRGB(0.99, 0.99, 0.995)
            c.setStrokeColorRGB(0.64, 0.68, 0.71)
            c.setLineWidth(0.7)
            c.rect(x, ry, w, row_h1, fill=1, stroke=1)
            c.setFillColorRGB(0.11, 0.14, 0.17)
            c.setFont("Helvetica-Bold" if is_label else "Helvetica", 8.8)
            c.drawString(x + 8, ry + 10, str(val))
            x += w

    # ── 2. Verified Carbon Intensity & CBAM Financial Exposure ─────────────
    y2 = t1_y - len(rows1) * row_h1 - 24
    c.setFillColorRGB(0.11, 0.14, 0.16)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(M, y2, "2. Verified Carbon Intensity & CBAM Financial Exposure")

    k_top = y2 - 10
    kh_h = 25
    kv_h = 46
    gap_see = r["see"] - float(i["buyer_limit"])
    k_cols = [
        (118, "Specific Embedded (SEE)", f'{r["see"]:.4f} tCO2e/t', None),
        (
            136,
            "Buyer Limit",
            f'{i["buyer_limit"]:.3f} tCO2e/t',
            f"(Gap: {gap_see:+.4f})",
        ),
        (126, "Total Embedded Emissions", f'{total_co2:,.2f} tCO2e', None),
        (
            CW - 380,
            "CBAM Exposure (2026 / 2034 Base)",
            f'EUR {fc[0]["base"]:.2f}/t  ->  EUR {fc[-1]["base"]:.2f}/t',
            f'2034 Batch: EUR {fc[-1]["base_batch"]:,.0f}',
        ),
    ]
    kx = M
    for kw, head_t, val_t, sub_t in k_cols:
        c.setFillColorRGB(0.15, 0.41, 0.34)
        c.setStrokeColorRGB(0.55, 0.63, 0.60)
        c.setLineWidth(0.7)
        c.rect(kx, k_top - kh_h, kw, kh_h, fill=1, stroke=1)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 8.4)
        c.drawCentredString(kx + kw / 2, k_top - 16, head_t)

        c.setFillColorRGB(0.91, 0.94, 0.93)
        c.rect(kx, k_top - kh_h - kv_h, kw, kv_h, fill=1, stroke=1)
        c.setFillColorRGB(0.10, 0.14, 0.16)
        c.setFont("Helvetica-Bold", 9.8)
        if sub_t:
            c.drawCentredString(kx + kw / 2, k_top - kh_h - 19, val_t)
            c.setFont("Helvetica-Bold", 8.4)
            c.drawCentredString(kx + kw / 2, k_top - kh_h - 34, sub_t)
        else:
            c.drawCentredString(kx + kw / 2, k_top - kh_h - 26, val_t)
        kx += kw

    # ── 3. Scope-Wise & Precursor Embedded Emissions Breakdown ─────────────
    y3 = k_top - kh_h - kv_h - 24
    c.setFillColorRGB(0.11, 0.14, 0.16)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(M, y3, "3. Scope-Wise & Precursor Embedded Emissions Breakdown")

    t3_top = y3 - 10
    t3_hh = 25
    t3_rh = 27
    t3_fh = 30
    w3 = [158, 198, 68, 67, CW - 491]
    headers3 = ["Emission Source Category", "Methodology / Factor Basis", "Total (tCO2e)", "SEE (tCO2e/t)", "Share"]
    x = M
    for ci, htxt in enumerate(headers3):
        c.setFillColorRGB(0.14, 0.24, 0.34)
        c.setStrokeColorRGB(0.55, 0.60, 0.64)
        c.setLineWidth(0.7)
        c.rect(x, t3_top - t3_hh, w3[ci], t3_hh, fill=1, stroke=1)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 8.4)
        if ci >= 2:
            c.drawRightString(x + w3[ci] - 7, t3_top - 16, htxt)
        else:
            c.drawString(x + 7, t3_top - 16, htxt)
        x += w3[ci]

    fuel_tot = sum(r["fuel"].values())
    proc_tot = sum(r["process"].values())
    elec_tot = float(r.get("electricity", 0.0))
    prec_tot = sum(r["precursors"].values())

    scope_rows = [
        (
            "Scope 1 — Direct Fuel Combustion",
            f'IPCC Fuel NCV x EF ({i.get("coking_coal",0)+i.get("coal",0)+i.get("natural_gas",0)+i.get("diesel",0):,.0f} t fuels)',
            fuel_tot,
        ),
        (
            "Scope 1 — Process Emissions",
            f'Limestone ({i.get("limestone",0):,.0f} t) & Electrodes ({i.get("electrode",0):,.1f} t)',
            proc_tot,
        ),
        (
            "Scope 2 — Grid Power",
            f'Grid EF ({i.get("electricity_mwh",0):,.1f} MWh purchased)',
            elec_tot,
        ),
        (
            "Precursor Embedded (Bought-in Iron)",
            f'Pig Iron ({i.get("pig_iron",0):,.0f} t) + DRI ({i.get("dri",0):,.0f} t)',
            prec_tot,
        ),
    ]

    for r_idx, (cat, basis, val) in enumerate(scope_rows):
        ry = t3_top - t3_hh - (r_idx + 1) * t3_rh
        x = M
        bg = (0.99, 0.99, 0.995) if r_idx % 2 == 0 else (0.94, 0.96, 0.96)
        vals = [cat, basis, f"{val:,.2f}", f"{val / tonnes:.4f}", f"{val / share_denom * 100:.1f}%"]
        for ci, vtxt in enumerate(vals):
            c.setFillColorRGB(*bg)
            c.setStrokeColorRGB(0.68, 0.72, 0.75)
            c.rect(x, ry, w3[ci], t3_rh, fill=1, stroke=1)
            c.setFillColorRGB(0.11, 0.14, 0.17)
            c.setFont("Helvetica", 8.5)
            if ci >= 2:
                c.drawRightString(x + w3[ci] - 7, ry + 10, vtxt)
            else:
                c.drawString(x + 7, ry + 10, vtxt)
            x += w3[ci]

    # Total Row
    fy = t3_top - t3_hh - len(scope_rows) * t3_rh - t3_fh
    x = M
    f_vals = [
        "TOTAL EMBEDDED EMISSIONS",
        f'Decision: {d["status"]} ({d["ratio"]*100:.0f}% of buyer limit)',
        f"{total_co2:,.2f}",
        f'{r["see"]:.4f}',
        "100.0%",
    ]
    for ci, vtxt in enumerate(f_vals):
        c.setFillColorRGB(0.86, 0.90, 0.92)
        c.setStrokeColorRGB(0.60, 0.65, 0.69)
        c.rect(x, fy, w3[ci], t3_fh, fill=1, stroke=1)
        c.setFillColorRGB(0.08, 0.12, 0.15)
        c.setFont("Helvetica-Bold", 8.8)
        if ci >= 2:
            c.drawRightString(x + w3[ci] - 7, fy + 11, vtxt)
        else:
            c.drawString(x + 7, fy + 11, vtxt)
        x += w3[ci]

    # ── 4. AI/ML Shop-Floor Quality Audit & Decarbonization Plan ───────────
    y4 = fy - 24
    c.setFillColorRGB(0.11, 0.14, 0.16)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(M, y4, "4. AI/ML Shop-Floor Quality Audit & Decarbonization Plan")

    audit_status = "PASSED — Within Normal Operating Envelope" if not anomalies else f"FLAGGED — {len(anomalies)} Anomaly Alert(s)"
    c.setFont("Helvetica-BoldOblique", 8.6)
    c.setFillColorRGB(0.11, 0.14, 0.17)
    c.drawString(M, y4 - 16, f'Isolation Forest Audit Status: {audit_status} (Route: {i["route"]} | Flags: {len(anomalies)})')
    c.setFont("Helvetica-Oblique", 8.2)
    c.setFillColorRGB(0.28, 0.34, 0.38)
    if anomalies:
        c.drawString(M, y4 - 28.5, _truncate("Primary alert: " + anomalies[0]["title"] + " — " + anomalies[0]["detail"], 104))
    else:
        c.drawString(M, y4 - 28.5, "Computed via deterministic IPCC/CEA factors and screened by Isolation Forest shop-floor anomaly guard.")

    t4_top = y4 - 38
    t4_hh = 25
    bottom_limit = 34
    rec_rows = recs[:4]
    if not rec_rows:
        rec_rows = [{"title": "No additional route levers triggered", "note": "", "saving": 0.0, "eur_full": 0.0}]

    # Stretch Section 4 table rows dynamically so the report fills the entire page cleanly
    avail_rows_h = max(36.0, (t4_top - t4_hh) - bottom_limit)
    t4_rh = avail_rows_h / len(rec_rows)

    w4 = [38, 254, 82, 118, CW - 492]
    headers4 = ["Rank", "Recommended Decarbonization Action", "SEE Drop", "Full CBAM Savings", "Share Cut"]
    x = M
    for ci, htxt in enumerate(headers4):
        c.setFillColorRGB(0.15, 0.45, 0.51)
        c.setStrokeColorRGB(0.55, 0.63, 0.65)
        c.setLineWidth(0.7)
        c.rect(x, t4_top - t4_hh, w4[ci], t4_hh, fill=1, stroke=1)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 8.4)
        if ci == 0:
            c.drawCentredString(x + w4[ci] / 2, t4_top - 16, htxt)
        elif ci >= 2:
            c.drawRightString(x + w4[ci] - 7, t4_top - 16, htxt)
        else:
            c.drawString(x + 7, t4_top - 16, htxt)
        x += w4[ci]

    see_denom = max(float(r.get("see", 0.0)), 1e-9)
    for r_idx, o in enumerate(rec_rows):
        ry = t4_top - t4_hh - (r_idx + 1) * t4_rh
        x = M
        bg = (0.99, 0.99, 0.995) if r_idx % 2 == 0 else (0.93, 0.95, 0.96)
        sav = float(o.get("saving", 0.0))
        eur_t = float(o.get("eur_full", 0.0))
        pct_cut = sav / see_denom * 100.0
        vals4 = [
            f"#{r_idx + 1}",
            _truncate(o.get("title", ""), 46),
            f"-{sav:.3f} t/t",
            f"EUR {eur_t:,.2f}/t (EUR {eur_t * tonnes:,.0f})",
            f"{pct_cut:.1f}%",
        ]
        note_text = _truncate(o.get("note", ""), 54)
        for ci, vtxt in enumerate(vals4):
            c.setFillColorRGB(*bg)
            c.setStrokeColorRGB(0.68, 0.72, 0.75)
            c.rect(x, ry, w4[ci], t4_rh, fill=1, stroke=1)
            c.setFillColorRGB(0.11, 0.14, 0.17)
            c.setFont("Helvetica-Bold" if ci == 0 else "Helvetica", 8.5)
            text_y = ry + t4_rh / 2 - 3
            if ci == 1 and note_text and t4_rh >= 28:
                c.setFont("Helvetica-Bold", 8.5)
                c.drawString(x + 7, ry + t4_rh * 0.56, vtxt)
                c.setFillColorRGB(0.35, 0.42, 0.46)
                c.setFont("Helvetica", 7.4)
                c.drawString(x + 7, ry + t4_rh * 0.24, note_text)
            elif ci == 0:
                c.drawCentredString(x + w4[ci] / 2, text_y, vtxt)
            elif ci >= 2:
                c.drawRightString(x + w4[ci] - 7, text_y, vtxt)
            else:
                c.drawString(x + 7, text_y, vtxt)
            x += w4[ci]

    # Tiny digest signature line along very bottom margin
    c.setFillColorRGB(0.42, 0.47, 0.50)
    c.setFont("Courier", 6.8)
    c.drawString(M, 18, f"SHA-256: {digest}")
    c.setFont("Helvetica-Oblique", 6.8)
    c.drawRightString(M + CW, 18, "Pre-verification estimate · Not an official CBAM declaration until verified")

    c.save()
    return buf.getvalue()
