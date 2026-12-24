# -*- coding: utf-8 -*-
"""Почасовой сборщик Meteora DAMM v2 (отдельно от collect.py). Таблица snap2 в meteora.db.
Топ-300 по объёму 24ч + топ-100 по TVL. Лог collect2.log"""
import os, json, time, sqlite3, urllib.request, datetime
D = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(D, "meteora.db"); LOG = os.path.join(D, "collect2.log")
API = "https://damm-v2.datapi.meteora.ag/pools?page=%d&page_size=100&sort_by=%s"
def log(s):
    open(LOG, "a", encoding="utf-8").write("%s %s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), s))
def get(u):
    for a in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read())
        except Exception as e: err = e; time.sleep(3)
    raise err
def main():
    ts = int(time.time()); seen = {}
    for sort, pages in (("volume_24h:desc", 3), ("tvl:desc", 1)):
        for pg in range(1, pages + 1):
            for p in get(API % (pg, sort)).get("data", []):
                seen[p["address"]] = p
    rows = []
    for a, p in seen.items():
        x, y, pc, v, f = p["token_x"], p["token_y"], p["pool_config"], p["volume"], p["fees"]
        rows.append((ts, a, p["name"], p["tvl"], p["current_price"], v["1h"], v["4h"], v["24h"], f["1h"], f["24h"],
            p["created_at"], pc["base_fee_pct"], pc["collect_fee_mode"], int(bool(pc["concentrated_liquidity"])), pc.get("compounding_fee_pct"),
            int(bool(pc.get("dynamic_fee_initialized"))), int(bool(pc.get("is_fee_scheduler_active"))), p.get("permanent_lock_liquidity"),
            x["symbol"], x.get("market_cap"), x.get("holders"), int(bool(x.get("is_verified"))), y["symbol"]))
    if len(rows) < 200: raise RuntimeError("мало пулов %d" % len(rows))
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS snap2(ts INT,pool TEXT,name TEXT,tvl REAL,price REAL,vol1h REAL,vol4h REAL,vol24h REAL,
      fee1h REAL,fee24h REAL,created_ms INT,base_fee REAL,collect_mode INT,concentrated INT,compounding_pct REAL,dyn_init INT,sched_active INT,
      perm_lock REAL,x_sym TEXT,x_mcap REAL,x_holders INT,x_verified INT,y_sym TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS i_snap2 ON snap2(pool, ts)")
    c.executemany("INSERT INTO snap2 VALUES(%s)" % ",".join("?" * 23), rows); c.commit()
    log("OK %d пулов" % len(rows))
if __name__ == "__main__":
    try: main()
    except Exception as e: log("FAIL %r" % e)
