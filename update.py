# -*- coding: utf-8 -*-
"""每月自動更新：抓移民署最新統計 → 解析驗證 → 重建 index.html。

資料來源（內政部移民署）：
1. 流量：大陸地區人民、港澳居民、無戶籍國民來臺居留、定居人數統計表
   （最新一期檔案即含全部歷史：80-104 年度表 + 105 年起各年逐月 sheet）
2. 存量：外籍配偶人數與大陸(含港澳)配偶人數按證件分
   （76 年起累計、按現持證件分；年底快照存 stock_yearend.json，最新月份另加一點）
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pandas as pd
import re, json, os, urllib.request, urllib.parse, datetime

BASE = "https://www.immigration.gov.tw"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
HERE = os.path.dirname(os.path.abspath(__file__))

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=90).read()

def listing(node):
    """列出該統計節點的 xls 附件 [(path, year, month), ...]"""
    now = datetime.date.today()
    sdate = f"{now.year - 2}01"
    edate = f"{now.year + 1}12"
    html = fetch(f"{BASE}/5385/7344/7350/{node}/?alias=settledown&sdate={sdate}&edate={edate}").decode("utf-8", "replace")
    out = []
    for m in re.finditer(r'href="(/media/\d+/[^"]+?(\d{5,6})\.(?:xls|xlsx))"', html):
        code = m.group(2)
        y, mo = int(code[:3]), int(code[3:])
        if 1 <= mo <= 12 and 100 <= y <= 200:
            out.append((m.group(1), y, mo))
    return out

def download(path, fn):
    url = BASE + urllib.parse.quote(path)
    open(fn, "wb").write(fetch(url))
    return fn

# ---------- 流量表解析 ----------
def parse_flow(fn):
    xl = pd.ExcelFile(fn)
    annual, monthly, annual_new = [], [], []
    df = xl.parse("80年至104年", header=None)
    for _, r in df.iterrows():
        m = re.match(r"^(\d{2,3})$", str(r[0]).strip())
        if not m or int(m.group(1)) < 95:
            continue
        annual.append(dict(year=int(m.group(1)),
            ml_res=int(r[2]), ml_set=int(r[3]), hm_res=int(r[5]), hm_set=int(r[6]),
            nw_res=int(r[8]), nw_set=int(r[9])))
    for s in xl.sheet_names:
        m = re.match(r"^(\d{3})年", s)
        if not m:
            continue
        yy = int(m.group(1))
        d = xl.parse(s, header=None)
        hdr = next(i for i in range(min(8, len(d))) if d.iloc[i].astype(str).str.contains("居留許可").any())
        grp = " ".join(str(x) for x in d.iloc[hdr - 1].tolist())
        assert all(k in grp for k in ("大陸", "香港", "澳門", "無戶籍")), f"{s}: 群組欄不符"
        def num(v):
            try:
                return int(v) if pd.notna(v) else None
            except (ValueError, TypeError):
                return None
        for i in range(hdr + 1, len(d)):
            lab = str(d.iloc[i, 0]).strip()
            vals = d.iloc[i, 1:9].tolist()
            if all(num(v) is None for v in vals):
                continue
            row = dict(
                ml_res=num(vals[0]), ml_set=num(vals[1]),
                hm_res=(num(vals[2]) or 0) + (num(vals[4]) or 0),
                hm_set=(num(vals[3]) or 0) + (num(vals[5]) or 0),
                hk_res=num(vals[2]), hk_set=num(vals[3]),
                mo_res=num(vals[4]), mo_set=num(vals[5]),
                nw_res=num(vals[6]), nw_set=num(vals[7]))
            mm = re.match(r"^(\d{1,2})月$", lab)
            if mm:
                monthly.append(dict(year=yy, month=int(mm.group(1)), **row))
            elif re.match(rf"^{yy}年", lab):
                annual_new.append(dict(year=yy, **row))
    monthly.sort(key=lambda r: (r["year"], r["month"]))
    annual_new.sort(key=lambda r: r["year"])
    for a in annual_new:  # 完整年度：月加總 = 年度合計
        ms = [r for r in monthly if r["year"] == a["year"]]
        if len(ms) == 12:
            for k in ("ml_res", "ml_set", "hm_res", "hm_set", "nw_res", "nw_set"):
                assert sum(r[k] for r in ms) == a[k], f'{a["year"]} {k} 月加總不符'
    return annual, annual_new, monthly

# ---------- 存量表解析 ----------
FW = r"[\s　]*"
def pat(s):
    return FW.join(list(s))

def parse_stock(fn, ym):
    df = pd.ExcelFile(fn).parse(0, header=None)
    nr, nc = df.shape
    c0 = hdr0 = None
    for i in range(min(8, nr)):
        for j in range(nc):
            v = df.iat[i, j]
            if isinstance(v, str) and re.search(pat("大陸地區"), v):
                c0, hdr0 = j, i
                break
        if c0 is not None:
            break
    assert c0 is not None, f"{fn}: 找不到大陸地區區塊"
    cols = {}
    for i in range(hdr0, min(hdr0 + 5, nr)):
        for j in range(c0, nc):
            v = df.iat[i, j]
            if not isinstance(v, str):
                continue
            if re.search(pat("入出境"), v): cols.setdefault("union", j)
            elif re.search(pat("依親"), v): cols.setdefault("dep", j)
            elif re.search(pat("長期"), v): cols.setdefault("long", j)
            elif re.search(pat("港澳"), v): cols.setdefault("hm0", j)
            elif re.search(pat("定居"), v):
                if "hm0" in cols and j > cols["hm0"]: cols.setdefault("hm_set", j)
                else: cols.setdefault("settle", j)
            elif re.search(pat("居留證"), v) and "hm0" in cols and j > cols["hm0"]:
                cols.setdefault("hm_resid", j)
    r_tot = None
    for i in range(hdr0, nr):
        has_label = any(isinstance(df.iat[i, j], str) and re.fullmatch(pat("總計"), df.iat[i, j].strip())
                        for j in range(0, c0 + 1))
        if has_label and isinstance(df.iat[i, c0], (int, float)) and pd.notna(df.iat[i, c0]):
            r_tot = i
            break
    assert r_tot is not None, f"{fn}: 找不到總計列"
    row = df.iloc[r_tot]
    g = lambda j: int(row[j])
    rec = dict(ym=ym,
        ml_total=g(c0), ml_union=g(cols["union"]),
        ml_dep=g(cols["dep"]), ml_long=g(cols["long"]), ml_settle=g(cols["settle"]),
        hm_total=g(cols["hm0"]), hm_resid=g(cols["hm_resid"]), hm_settle=g(cols["hm_set"]))
    rec["ml_resid"] = rec["ml_dep"] + rec["ml_long"]
    assert rec["ml_union"] + rec["ml_resid"] + rec["ml_settle"] == rec["ml_total"], f"{fn}: 大陸三階段加總不符"
    assert rec["hm_resid"] + rec["hm_settle"] == rec["hm_total"], f"{fn}: 港澳加總不符"
    return rec

def main():
    os.chdir(HERE)
    # 1. 流量：抓最新一期
    flow = listing(8883)
    assert flow, "流量列表為空"
    path, y, m = max(flow, key=lambda t: (t[1], t[2]))
    print(f"流量最新：{y}年{m}月 {path}")
    fn = download(path, "flow_latest" + os.path.splitext(path)[1])
    annual, annual_new, monthly = parse_flow(fn)
    print(f"  年度 {len(annual)}+{len(annual_new)} 筆、逐月 {len(monthly)} 筆")

    # 2. 存量：年底快照 + 最新月
    yearend = json.load(open("stock_yearend.json", encoding="utf-8"))
    have = max(r["ym"] for r in yearend)
    spouse = listing(8887)
    assert spouse, "存量列表為空"
    for p, sy, sm in sorted(spouse, key=lambda t: (t[1], t[2])):
        if sm == 12 and sy * 100 + 12 > have:
            f = download(p, f"stock_{sy}12" + os.path.splitext(p)[1])
            yearend.append(parse_stock(f, sy * 100 + 12))
            print(f"  新增年底快照 {sy}12")
    yearend.sort(key=lambda r: r["ym"])
    json.dump(yearend, open("stock_yearend.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sp, sy, sm = max(spouse, key=lambda t: (t[1], t[2]))
    stock = list(yearend)
    if sy * 100 + sm > yearend[-1]["ym"]:
        f = download(sp, "stock_latest" + os.path.splitext(sp)[1])
        stock.append(parse_stock(f, sy * 100 + sm))
    print(f"存量最新：{stock[-1]['ym']}，共 {len(stock)} 點")

    # 3. 重建頁面
    data = dict(annual=annual, annual_new=annual_new, monthly=monthly, stock=stock,
                built=datetime.date.today().isoformat())
    json.dump(data, open("data.json", "w", encoding="utf-8"), ensure_ascii=False)
    tpl = open("template.html", encoding="utf-8").read()
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    open("index.html", "w", encoding="utf-8").write(html)
    print(f"index.html 已重建（資料至 {monthly[-1]['year']}年{monthly[-1]['month']}月）")

if __name__ == "__main__":
    main()
