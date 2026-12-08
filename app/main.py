import json, sqlite3, uuid, datetime as dt
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .engine.emissions import compute, FACTORS
from .engine.cbam import forecast
from .ml.anomaly import detect
from .ml.recommend import recommend
from .receipt import seal as sealer, pdf as pdfgen

BASE = Path(__file__).parent
DB = BASE / "border_zero.db"
app = FastAPI(title="BORDER-ZERO")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
tpl = Jinja2Templates(directory=BASE / "templates")

NUM = ["tonnes", "coking_coal", "coal", "natural_gas", "diesel", "limestone", "electrode",
       "electricity_mwh", "pig_iron", "dri", "buyer_limit", "carbon_paid"]
PRODUCTS = {"7208": "Flat-rolled, hot-rolled (7208)", "7213": "Wire rod (7213)", "7214": "Bars and rods (7214)",
            "7216": "Sections (7216)", "7306": "Tubes and pipes (7306)"}


def db():
    con = sqlite3.connect(DB)
    con.execute("create table if not exists receipts(id text primary key, payload text, hash text, sig text)")
    return con


def decide(see, limit, flags):
    ratio = see / limit
    high = any(f["level"] == "high" for f in flags)
    if ratio <= 1 and not flags:
        return {"status": "ALLOW", "ratio": ratio, "reason": "Within the buyer limit and no anomalies."}
    if ratio <= 1:
        return {"status": "REVIEW", "ratio": ratio, "reason": "Within the limit, but the input data shows anomalies."}
    if ratio <= 1.10 or (high and ratio <= 1.10):
        return {"status": "REVIEW", "ratio": ratio, "reason": f"{(ratio-1)*100:.1f}% above the buyer limit, inside the 10% review margin."}
    return {"status": "BLOCK", "ratio": ratio, "reason": f"{(ratio-1)*100:.1f}% above the buyer limit, beyond the 10% review margin."}


@app.get("/")
def home(request: Request):
    return tpl.TemplateResponse(request, "index.html")


@app.get("/new")
def new(request: Request):
    return tpl.TemplateResponse(request, "new.html", {"routes": FACTORS["routes"], "products": PRODUCTS})


@app.post("/calculate")
async def calculate(request: Request):
    form = await request.form()
    try:
        d = {k: float(form.get(k) or 0) for k in NUM}
        if d["tonnes"] <= 0 or d["buyer_limit"] <= 0:
            raise ValueError
    except ValueError:
        return tpl.TemplateResponse(request, "new.html", {"routes": FACTORS["routes"], "products": PRODUCTS,
                                    "error": "Enter output tonnes and the buyer limit as numbers above zero."}, status_code=422)
    route = form.get("route") if form.get("route") in FACTORS["routes"] else "BF-BOF"
    res = compute(d)
    flags = detect(route, res)
    fc = forecast(res["see"], d["tonnes"], d["carbon_paid"])
    payload = {
        "input": {**d, "company": form.get("company", "")[:80], "batch_id": form.get("batch_id", "")[:40],
                  "product": form.get("product", "7208"), "route": route},
        "result": res, "anomalies": flags, "forecast": fc,
        "recommendations": recommend(route, res, FACTORS["ets"]["base"][0], d["carbon_paid"]),
        "decision": decide(res["see"], d["buyer_limit"], flags),
        "factor_version": FACTORS["version"],
        "issued_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    rid = uuid.uuid4().hex[:10].upper()
    digest, sig = sealer.seal(payload)
    with db() as con:
        con.execute("insert into receipts values(?,?,?,?)", (rid, json.dumps(payload), digest, sig))
    return RedirectResponse(f"/r/{rid}", status_code=303)


def load(rid):
    row = db().execute("select payload, hash, sig from receipts where id=?", (rid.upper(),)).fetchone()
    return (json.loads(row[0]), row[1], row[2]) if row else None


@app.get("/r/{rid}")
def result(request: Request, rid: str):
    r = load(rid)
    if not r:
        return tpl.TemplateResponse(request, "verify.html", {"rid": rid, "state": "missing"}, status_code=404)
    return tpl.TemplateResponse(request, "result.html", {"rid": rid.upper(), "p": r[0], "hash": r[1], "sig": r[2],
                                "products": PRODUCTS, "fuels": FACTORS["fuels"], "routes": FACTORS["routes"]})


@app.get("/r/{rid}/pdf")
def pdf(request: Request, rid: str):
    r = load(rid)
    if not r:
        return Response("Not found", status_code=404)
    url = str(request.base_url).rstrip("/") + f"/verify/{rid.upper()}"
    data = pdfgen.build(rid.upper(), r[0], r[1], r[2], url)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="border-zero-{rid.upper()}.pdf"'})


@app.get("/verify")
def verify_form(request: Request):
    return tpl.TemplateResponse(request, "verify.html", {"rid": "", "state": "form"})


@app.get("/verify/{rid}")
def verify(request: Request, rid: str):
    r = load(rid)
    if not r:
        return tpl.TemplateResponse(request, "verify.html", {"rid": rid, "state": "missing"}, status_code=404)
    ok = sealer.check(*r)
    return tpl.TemplateResponse(request, "verify.html", {"rid": rid.upper(), "state": "valid" if ok else "tampered",
                                "p": r[0], "hash": r[1]})
