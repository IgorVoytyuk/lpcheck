# -*- coding: utf-8 -*-
"""Почасовой сборщик Meteora DLMM. Запуск: python collect.py [--check]
 collect: топ-400 пулов по объёму 24ч -> SQLite (snap) ; лог collect.log
 --check: сторож — если последний снимок старше 150 мин, шлёт TG (не чаще раза в 6ч)."""
import sys, os, json, time, sqlite3, urllib.request, subprocess, datetime
D = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(D, "meteora.db")
LOG = os.path.join(D, "collect.log")
ALERT = os.path.join(D, "last_alert.txt")
TG = None  # alert hook removed in the public copy
PY = r"C:\Python314\python.exe"
API = "https://dlmm.datapi.meteora.ag/pools?page=%d&page_size=100&sort_by=volume_24h:desc"

def log(s):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), s))

def tg(text):
    if not TG: return
    try:
        if os.path.exists(ALERT) and time.time() - os.path.getmtime(ALERT) < 6 * 3600:
            return
        p = os.path.join(D, "_msg.txt")
        open(p, "w", encoding="utf-8").write(text)
        subprocess.run([PY, TG, "--file", p], timeout=60)
        open(ALERT, "w").write(str(time.time()))
    except Exception as e:
        log("tg fail %r" % e)

def db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS snap(
      ts INTEGER, pool TEXT, name TEXT, bin_step INT, base_fee REAL, dyn_fee REAL,
      tvl REAL, price REAL, vol30m REAL, vol1h REAL, vol4h REAL, vol24h REAL,
      fee30m REAL, fee1h REAL, fee24h REAL, created_ms INT,
      x_sym TEXT, x_mcap REAL, x_holders INT, x_freeze_off INT, x_verified INT,
      y_sym TEXT, y_mcap REAL)""")
    c.execute("CREATE INDEX IF NOT EXISTS i_snap ON snap(pool, ts)")
    c.execute("CREATE INDEX IF NOT EXISTS i_ts ON snap(ts)")
    return c

def get(url):
    for a in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read())
        except Exception as e:
            err = e; time.sleep(3)
    raise err

def collect():
    ts = int(time.time()); rows = []
    for pg in range(1, 5):
        d = get(API % pg)
        for p in d.get("data", []):
            x, y, pc = p["token_x"], p["token_y"], p["pool_config"]
            v, f = p["volume"], p["fees"]
            rows.append((ts, p["address"], p["name"], pc["bin_step"], pc["base_fee_pct"], p.get("dynamic_fee_pct"),
                p["tvl"], p["current_price"], v["30m"], v["1h"], v["4h"], v["24h"], f["30m"], f["1h"], f["24h"], p["created_at"],
                x["symbol"], x.get("market_cap"), x.get("holders"), int(bool(x.get("freeze_authority_disabled"))), int(bool(x.get("is_verified"))),
                y["symbol"], y.get("market_cap")))
    if len(rows) < 300:
        raise RuntimeError("мало пулов: %d" % len(rows))
    c = db(); c.executemany("INSERT INTO snap VALUES(%s)" % ",".join("?" * 23), rows); c.commit()
    n = c.execute("SELECT count(*), count(distinct ts) FROM snap").fetchone()
    log("OK %d пулов; всего строк %d, снимков %d" % (len(rows), n[0], n[1]))

def check():
    try:
        last = db().execute("SELECT max(ts) FROM snap").fetchone()[0] or 0
    except Exception as e:
        last = 0
    age = (time.time() - last) / 60
    log("check: последний снимок %.0f мин назад" % age)
    if age > 150:
        tg("Крипта: сборщик Meteora молчит %.0f мин (последний снимок устарел). Смотреть Desktop\\crypto\\collector\\collect.log" % age)

if __name__ == "__main__":
    try:
        check() if "--check" in sys.argv else collect()
    except Exception as e:
        log("FAIL %r" % e)
        tg("Крипта: сборщик Meteora упал: %r" % e)
        sys.exit(1)
