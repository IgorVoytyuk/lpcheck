# Builds docs/index.html + docs/predictions.json from the collector DBs. Read-only. No wallets, no trades.
import sqlite3, os, sys, json, time, html
HERE = os.path.dirname(os.path.abspath(__file__))
COL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "collector")
sys.path.insert(0, COL)
import signals as S
ts, res, rej = S.scan()
c = sqlite3.connect(os.path.join(COL, "paper_twin.db"))
rows = c.execute("select name,t0,t1,net_pred,pnl,status,fees from pos").fetchall()
closed = [r for r in rows if r[5] == "closed"]
openp = [r for r in rows if r[5] == "open"]
POS = S.POS
sc = {"closed": len(closed), "open": len(openp)}
if closed:
    pn = [r[4] / POS * 100 for r in closed]; pr = [r[3] * 100 for r in closed]
    sc.update(mean_actual_pct=sum(pn) / len(pn), mean_pred_pct=sum(pr) / len(pr), hit=sum(1 for a in pn if a > 0) / len(pn))
json.dump({"generated_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "snapshot_ts": ts, "scoreboard": sc,
           "pools": [{k: r[k] for k in ("name", "tvl", "net", "fee_h", "sigma_h", "n", "go")} for r in res],
           "rejected": rej}, open(os.path.join(HERE, "docs", "predictions.json"), "w"), indent=1)
e = html.escape
tr = "".join("<tr><td>%s</td><td>$%.0fk</td><td class=%s>%+.1f%%</td><td>%d h</td></tr>" % (
    e(r["name"]), r["tvl"] / 1000, "g" if r["go"] else "", r["net"] * 100, r["n"]) for r in res[:60])
if closed:
    s = "Closed paper positions: <b>%d</b> (need 100+ before any conclusion). Mean predicted net: %+.2f%%, mean actual: %+.2f%%, share positive: %.0f%%." % (
        sc["closed"], sc["mean_pred_pct"], sc["mean_actual_pct"], sc["hit"] * 100)
else:
    s = "Closed paper positions: <b>0</b> so far (%d open). Nothing can be concluded yet." % sc["open"]
page = """<!doctype html><meta charset=utf-8><title>Open Meteora LP Reality Check</title>
<style>body{font:15px system-ui;max-width:860px;margin:2em auto;padding:0 1em;color:#222}table{border-collapse:collapse;width:100%%}td,th{border-bottom:1px solid #ddd;padding:4px 8px;text-align:right}td:first-child,th:first-child{text-align:left}.g{color:#0a7a2f;font-weight:600}.n{background:#fff6d6;padding:8px 12px;border-radius:6px}</style>
<h1>Open Meteora LP Reality Check</h1>
<p class=n>Research, not financial advice. Rule fixed before testing: range ±30%%, hold 72 h, expected net = fees − LVR − costs. All results are paper (virtual $%d); no real trades.</p>
<h2>Scoreboard (out of sample)</h2><p>%s</p>
<h2>Pools passing safety filters now (%d); data as of %s UTC</h2>
<table><tr><th>Pool</th><th>TVL</th><th>Expected net 72 h</th><th>History</th></tr>%s</table>
<p>Filters: TVL ≥ $50k, verified token, ≥1000 holders, age ≥ 7 days. Rejected: %s.</p>
<p>Code, method and raw data: see the repository README and METHOD.md. JSON: <a href=predictions.json>predictions.json</a>.</p>""" % (
    POS, s, len(res), time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts)), tr, e(", ".join("%s: %d" % kv for kv in rej.items())))
open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(page)
print("ok", sc, len(res))
