# -*- coding: utf-8 -*-
"""Сигналы входа DLMM по правилу «комиссии > LVR» (22.12). ТОЛЬКО ЧТЕНИЕ meteora.db, ничего не отправляет.
Правила ЗАФИКСИРОВАНЫ (не подгонять): диапазон ±30%, удержание 72 ч, порог 0.01 (=1% чистыми за 72 ч после издержек),
C=1.1 (измерено для ±30%, hist/cmap.json), lookback = всё доступное до 168 ч (мин. 24 снимка).
Фильтры ворот: TVL>=50k, x_verified=1, holders>=1000, возраст>=7 сут, TVL за 24 ч не упал >50%.
  python -I signals.py          -> текст (его же отдаёт Мироша)
  python -I signals.py --json"""
import sqlite3, math, os, sys, json, time, statistics as st
D = os.path.dirname(os.path.abspath(__file__))
W, H, THR, C, LP = 0.30, 72, 0.01, 1.1, 0.9
POS = 30.0; COST = 0.10 + 2 * 0.001 * POS
EFF = 1 / (1 - ((1 - W) / (1 + W)) ** 0.25)

def load(c, now=None):
    q = "select pool,name,ts,bin_step,tvl,price,fee1h,created_ms,x_holders,x_verified from snap order by pool,ts"
    d = {}
    for r in c.execute(q): d.setdefault(r[0], []).append(r)
    return d

def evaluate(rs, now_ts):
    """rs — снимки пула по возрастанию ts. Возвращает (dict | None, причина отказа)."""
    rs = [r for r in rs if r[2] <= now_ts][-169:]
    if len(rs) < 24: return None, "мало истории (%d снимков)" % len(rs)
    last = rs[-1]
    if now_ts - last[2] > 5400: return None, "нет свежего снимка"
    name, tvl, price = last[1], last[4] or 0, last[5]
    if tvl < 5e4: return None, "TVL < $50k"
    if not last[9]: return None, "токен не verified"
    if (last[8] or 0) < 1000: return None, "holders < 1000"
    if not last[7] or now_ts - last[7] / 1000 < 7 * 86400: return None, "возраст < 7 сут"
    day = [r for r in rs if r[2] <= last[2] - 23 * 3600]
    if day and day[-1][4] and tvl < 0.5 * day[-1][4]: return None, "TVL упал >50% за сутки"
    pr = [r[5] for r in rs if r[5] and r[5] > 0]
    if len(pr) < 24: return None, "нет цены"
    rets = [math.log(pr[i + 1] / pr[i]) for i in range(len(pr) - 1)]
    sig2 = st.pvariance(rets)
    fh = st.mean((r[6] or 0) for r in rs)
    edge_h = LP * C * fh / tvl - EFF * sig2 / 8
    net = edge_h * H - COST / POS
    return dict(pool=last[0], name=name, tvl=tvl, price=price, bin_step=last[3], fee_h=fh,
                sigma_h=math.sqrt(sig2), edge_h=edge_h, net=net, n=len(rs),
                go=net > THR), None

def scan(now_ts=None):
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(D, "meteora.db").replace("\\", "/"), uri=True)
    now_ts = now_ts or c.execute("select max(ts) from snap").fetchone()[0]
    res, rej = [], {}
    for p, rs in load(c).items():
        r, why = evaluate(rs, now_ts)
        if r: res.append(r)
        else: rej[why.split(" (")[0]] = rej.get(why.split(" (")[0], 0) + 1
    res.sort(key=lambda x: -x["net"])
    return now_ts, res, rej

def text():
    ts, res, rej = scan()
    age = (time.time() - ts) / 60
    go = [r for r in res if r["go"]]
    out = ["Сигналы Meteora DLMM (снимок %.0f мин назад, правило «комиссии > LVR», ±30%%, 72 ч, порог 1%%)." % age]
    if age > 150: out.append("ВНИМАНИЕ: сборщик отстал, данные старые.")
    out.append("Прошли фильтры безопасности: %d пулов, из них с сигналом входа: %d. Отсеяно: %s." % (
        len(res), len(go), ", ".join("%s — %d" % kv for kv in sorted(rej.items(), key=lambda x: -x[1])[:4])))
    for r in (go or res)[:5]:
        out.append("%s%s: чистый прогноз за 72 ч %+.1f%%, TVL $%.0fk, комиссии %.4f%% TVL/ч, σ %.2f%%/ч, истории %d ч" % (
            "✔ " if r["go"] else "· ", r["name"], r["net"] * 100, r["tvl"] / 1000, r["fee_h"] / r["tvl"] * 100, r["sigma_h"] * 100, r["n"]))
    if not go: out.append("Сигналов входа сейчас нет (· = ближайшие по прогнозу, но ниже порога).")
    out.append("Это бумага: реальных сделок нет, правило не проверено вне выборки (ждём ~27–28.12).")
    return "\n".join(out)

def verdict():
    ts, res, rej = scan()
    age = (time.time() - ts) / 60
    go = [r for r in res if r["go"]]
    if age > 150: return "Не могу дать вердикт: данные устарели на %.0f мин, сборщик отстал." % age
    if not go:
        best = res[0] if res else None
        s = "Нет, хороших точек входа сейчас нет: ни у одного из %d проверенных пулов комиссии не перекрывают потери с запасом (порог +1%% за 72 ч)." % len(res)
        if best: s += " Ближе всех %s: %+.1f%%." % (best["name"], best["net"] * 100)
        return s
    n = len(go)
    s = ["Да, %s: %d из %d проверенных пулов." % ("есть точки входа" if n > 1 else "есть точка входа", n, len(res))]
    for r in go[:3]:
        s.append("• %s: ожидаю %+.1f%% за 72 ч (комиссии минус потери от движения цены и издержки), TVL $%.0fk, истории %d ч." % (r["name"], r["net"] * 100, r["tvl"] / 1000, r["n"]))
    s.append("Уверенность невысокая: на истории правило работало (корреляция прогноза с результатом +0,3…+0,4), но вне выборки и на живых деньгах не проверено. "
             "Поэтому пока заходим только бумагой; реальный вход — после ворот и твоего «да».")
    return "\n".join(s)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--verdict" in sys.argv: print(verdict())
    elif "--json" in sys.argv:
        ts, res, rej = scan(); print(json.dumps({"ts": ts, "res": res, "rej": rej}, ensure_ascii=False))
    else: print(text())
