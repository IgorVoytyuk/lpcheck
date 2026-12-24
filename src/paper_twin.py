# -*- coding: utf-8 -*-
"""Бумажный журнал Мироши (22.12): виртуальные позиции по signals.py. Реальных сделок и ключей НЕТ.
Каждый час (после сборщика): обновить открытые (комиссии пока цена в диапазоне, стоимость по v3), закрыть через 72 ч,
открыть новые по сигналу (макс. 30 открытых, $30, одна на пул, ±30%). Журнал: paper_twin.db, paper_twin.log.
  python -I paper_twin.py [--report]"""
import sqlite3, os, sys, math, time
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import signals as S
POS, MAXOPEN, W, H, C, LP = S.POS, 30, S.W, S.H, S.C, S.LP
COST = S.COST

def val(L, p, pa, pb):
    sp, sa, sb = math.sqrt(p), math.sqrt(pa), math.sqrt(pb)
    if p <= pa: x, y = L * (1 / sa - 1 / sb), 0.0
    elif p >= pb: x, y = 0.0, L * (sb - sa)
    else: x, y = L * (1 / sp - 1 / sb), L * (sp - sa)
    return x * p + y

def db():
    c = sqlite3.connect(os.path.join(D, "paper_twin.db"))
    c.execute("""create table if not exists pos(id integer primary key, pool text, name text, t0 int, p0 real, pa real, pb real,
      L real, fees real default 0, last_ts int, status text default 'open', t1 int, pnl real, net_pred real)""")
    return c

def run():
    ts, res, rej = S.scan()
    m = sqlite3.connect(os.path.join(D, "meteora.db")); c = db()
    log = []
    for (pid, pool, name, t0, pa, pb, L, fees, last_ts) in c.execute("select id,pool,name,t0,pa,pb,L,fees,last_ts from pos where status='open'").fetchall():
        for t, tvl, p, f in m.execute("select ts,tvl,price,fee1h from snap where pool=? and ts>? order by ts", (pool, last_ts)):
            if p and pa <= p <= pb and tvl: fees += (f or 0) * LP * min(1.0, POS / tvl * C)
            last_ts, lp = t, p
            if t - t0 >= H * 3600: break
        row = m.execute("select price from snap where pool=? and ts=?", (pool, last_ts)).fetchone()
        v = val(L, row[0], pa, pb) if row and row[0] else POS
        c.execute("update pos set fees=?, last_ts=? where id=?", (fees, last_ts, pid))
        if last_ts - t0 >= H * 3600:
            pnl = fees + v - POS - COST
            c.execute("update pos set status='closed', t1=?, pnl=? where id=?", (last_ts, pnl, pid))
            log.append("закрыта %s: %+.2f$ (%+.2f%%)" % (name, pnl, pnl / POS * 100))
    nopen = c.execute("select count(*) from pos where status='open'").fetchone()[0]
    have = {r[0] for r in c.execute("select pool from pos where status='open'")}
    for r in res:
        if nopen >= MAXOPEN: break
        if not r["go"] or r["pool"] in have: continue
        p0 = r["price"]; pa, pb = p0 * (1 - W), p0 * (1 + W); L = POS / val(1.0, p0, pa, pb)
        c.execute("insert into pos(pool,name,t0,p0,pa,pb,L,last_ts,net_pred) values(?,?,?,?,?,?,?,?,?)",
                  (r["pool"], r["name"], ts, p0, pa, pb, L, ts, r["net"]))
        nopen += 1; log.append("открыта %s, прогноз %+.1f%%" % (r["name"], r["net"] * 100))
    c.commit()
    with open(os.path.join(D, "paper_twin.log"), "a", encoding="utf-8") as f:
        f.write("%s ts=%d открытых %d; %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), ts, nopen, "; ".join(log) or "без изменений"))

def report():
    c = db(); op = c.execute("select name,t0,fees,net_pred from pos where status='open'").fetchall()
    cl = c.execute("select name,pnl,net_pred from pos where status='closed'").fetchall()
    out = ["Бумажный журнал (виртуальные позиции $%d, ±30%%, 72 ч; реальных сделок нет)." % POS,
           "Открыто: %d%s" % (len(op), "".join("; %s (комиссии пока $%.2f)" % (n, f) for n, t, f, _ in op))]
    if cl:
        pn = [x[1] / POS * 100 for x in cl]
        out.append("Закрыто: %d, среднее %+.2f%%, в плюсе %d из %d, сумма %+.2f$ (прогноз был в среднем %+.1f%%)." % (
            len(cl), sum(pn) / len(pn), sum(v > 0 for v in pn), len(pn), sum(x[1] for x in cl), 100 * sum(x[2] for x in cl) / len(cl)))
    else: out.append("Закрытых пока нет: первая закроется через 72 ч после входа.")
    out.append("Для ворот нужно ≥100 закрытых позиций и плюс после издержек.")
    return "\n".join(out)

if __name__ == "__main__":
    if sys.stdout is not None: sys.stdout.reconfigure(encoding="utf-8")
    if "--report" in sys.argv: print(report())
    else:
        run()
        try:
            import paper_stocks; paper_stocks.run()
        except Exception as e:
            open(os.path.join(D, 'paper_stocks.log'), 'a', encoding='utf-8').write('ОШИБКА %r\n' % (e,))
        if sys.stdout is not None: print(report())
