import csv
import io
import json
import math
import os
import time
from datetime import datetime, timezone, timedelta
import requests
import pandas as pd
import yfinance as yf

TW_TZ = timezone(timedelta(hours=8))

# 18 大細分族群、114 檔上市(tse) / 上櫃(otc) 核心代表股
SECTORS_CONFIG = [
    {
        "id": "foundry", "name": "晶圓代工", "market": "上市櫃",
        "stocks": [
            ("tse", "2330", "台積電"), ("tse", "2303", "聯電"),
            ("tse", "6770", "力積電"), ("otc", "5347", "世界"), ("otc", "3707", "漢磊")
        ]
    },
    {
        "id": "equip", "name": "先進封裝設備", "market": "上市櫃",
        "stocks": [
            ("tse", "3583", "辛耘"), ("otc", "3131", "弘塑"),
            ("otc", "6187", "萬潤"), ("otc", "3680", "家登"),
            ("tse", "2467", "志聖"), ("otc", "5443", "均豪"),
            ("otc", "7734", "印能科技"), ("otc", "8064", "東捷"),
            ("otc", "8027", "鈦昇"), ("otc", "6640", "均華"),
            ("tse", "3535", "晶彩科"), ("tse", "2464", "盟立")
        ]
    },
    {
        "id": "fab", "name": "廠務無塵室", "market": "上市櫃",
        "stocks": [
            ("tse", "2404", "漢唐"), ("tse", "6139", "亞翔"),
            ("tse", "6691", "洋基工程"), ("tse", "6196", "帆宣"),
            ("otc", "5536", "聖暉*"), ("otc", "6667", "信紘科")
        ]
    },
    {
        "id": "osat", "name": "封測介面", "market": "上市櫃",
        "stocks": [
            ("tse", "3711", "日月光投控"), ("tse", "2449", "京元電子"),
            ("tse", "6239", "力成"), ("tse", "6515", "穎崴"),
            ("otc", "6223", "旺矽"), ("tse", "6257", "矽格"),
            ("otc", "3374", "精材")
        ]
    },
    {
        "id": "ic_design", "name": "IC設計IP", "market": "上市櫃",
        "stocks": [
            ("tse", "2454", "聯發科"), ("tse", "3661", "世芯-KY"),
            ("tse", "3443", "創意"), ("tse", "3034", "聯詠"),
            ("tse", "2379", "瑞昱"), ("otc", "5274", "信驊")
        ]
    },
    {
        "id": "mem", "name": "記憶體", "market": "上市櫃",
        "stocks": [
            ("tse", "2408", "南亞科"), ("tse", "2344", "華邦電"),
            ("tse", "2337", "旺宏"), ("otc", "3260", "威剛"),
            ("otc", "8299", "群聯"), ("tse", "4967", "十銓")
        ]
    },
    {
        "id": "ai", "name": "AI伺服器", "market": "上市",
        "stocks": [
            ("tse", "2317", "鴻海"), ("tse", "2382", "廣達"),
            ("tse", "3231", "緯創"), ("tse", "6669", "緯穎"),
            ("tse", "2356", "英業達")
        ]
    },
    {
        "id": "ai_power", "name": "AI伺服器電源", "market": "上市櫃",
        "stocks": [
            ("tse", "2308", "台達電"), ("tse", "2301", "光寶科"),
            ("tse", "6282", "康舒"), ("tse", "6412", "群電"),
            ("otc", "3211", "順達"), ("otc", "4931", "新盛力"),
            ("tse", "6781", "AES-KY")
        ]
    },
    {
        "id": "cool", "name": "散熱液冷", "market": "上市櫃",
        "stocks": [
            ("tse", "3017", "奇鋐"), ("otc", "3324", "雙鴻"),
            ("tse", "8996", "高力"), ("tse", "3653", "健策"),
            ("tse", "6805", "富世達"), ("tse", "2059", "川湖"),
            ("tse", "8210", "勤誠"), ("tse", "2421", "建準"),
            ("otc", "3483", "力致"), ("tse", "3338", "泰碩"),
            ("tse", "6591", "動力-KY"), ("tse", "6183", "關貿"),
            ("tse", "6230", "尼得科超眾")
        ]
    },
    {
        "id": "cpo", "name": "矽光子光通訊", "market": "上市櫃",
        "stocks": [
            ("otc", "3081", "聯亞"), ("otc", "4979", "華星光"),
            ("tse", "3450", "聯鈞"), ("otc", "3163", "波若威"),
            ("tse", "4977", "眾達-KY"), ("otc", "4971", "IET-KY"),
            ("otc", "3265", "台星科"), ("otc", "3234", "光環"),
            ("otc", "4908", "前鼎"), ("otc", "3363", "上詮"),
            ("tse", "6442", "光聖"), ("tse", "2345", "智邦")
        ]
    },
    {
        "id": "pcb_sub", "name": "PCB/ABF載板", "market": "上市",
        "stocks": [
            ("tse", "3037", "欣興"), ("tse", "8046", "南電"),
            ("tse", "3189", "景碩"), ("tse", "4958", "臻鼎-KY")
        ]
    },
    {
        "id": "pcb_opt", "name": "光模組高階板", "market": "上市",
        "stocks": [
            ("tse", "3037", "欣興"), ("tse", "4958", "臻鼎-KY"),
            ("tse", "2313", "華通")
        ]
    },
    {
        "id": "ccl", "name": "CCL膠布銅三雄", "market": "上市櫃",
        "stocks": [
            ("tse", "2383", "台光電"), ("otc", "6274", "台燿"),
            ("tse", "6213", "聯茂")
        ]
    },
    {
        "id": "pcb_rigid", "name": "高階硬板", "market": "上市櫃",
        "stocks": [
            ("tse", "2368", "金像電"), ("tse", "3044", "健鼎"),
            ("otc", "5439", "高技"), ("tse", "3715", "定穎投控"),
            ("tse", "2367", "燿華"), ("tse", "6552", "易華電")
        ]
    },
    {
        "id": "power", "name": "重電電網", "market": "上市",
        "stocks": [
            ("tse", "1519", "華城"), ("tse", "1513", "中興電"),
            ("tse", "1503", "士電"), ("tse", "1514", "亞力"), ("tse", "1609", "大亞")
        ]
    },
    {
        "id": "robot", "name": "機器人光學", "market": "上市",
        "stocks": [
            ("tse", "2049", "上銀"), ("tse", "2359", "所羅門"),
            ("tse", "3019", "亞光"), ("tse", "4576", "大銀微系統"),
            ("tse", "2464", "盟立"), ("tse", "3008", "大立光")
        ]
    },
    {
        "id": "ship", "name": "航運航空", "market": "上市",
        "stocks": [
            ("tse", "2603", "長榮"), ("tse", "2609", "陽明"),
            ("tse", "2615", "萬海"), ("tse", "2618", "長榮航"), ("tse", "2610", "華航")
        ]
    },
    {
        "id": "fin", "name": "金融傳產", "market": "上市",
        "stocks": [
            ("tse", "2881", "富邦金"), ("tse", "2882", "國泰金"),
            ("tse", "2891", "中信金"), ("tse", "2886", "兆豐金"),
            ("tse", "1301", "台塑"), ("tse", "2002", "中鋼")
        ]
    }
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def build_5m_slot_labels():
    labels = []
    cur = 9 * 60
    while cur < 13 * 60 + 30:
        labels.append(f"{cur // 60:02d}:{cur % 60:02d}")
        cur += 5
    return labels


SLOT_LABELS_5M = build_5m_slot_labels()


def safe_int(val):
    s = str(val).replace(",", "").strip()
    if not s or s in ("--", "-", "nan", "None"):
        return 0
    try:
        return int(float(s))
    except Exception:
        return 0


def safe_float(val):
    s = str(val).replace(",", "").strip()
    if not s or s in ("--", "-", "nan", "None"):
        return None
    try:
        f = float(s)
        return f if math.isfinite(f) else None
    except Exception:
        return None


def calc_day_avg(high_val, low_val):
    """當日均價 = ((當天最高價 - 當天最低價) / 2) + 當天最低價"""
    if high_val is None or low_val is None or high_val <= 0 or low_val <= 0:
        return None
    return round(((high_val - low_val) / 2.0) + low_val, 2)


def fetch_taiex_30d():
    """雙軌合併 TWSE MI_5MINS_HIST 與 yfinance ^TWII，確保絕不因缺少高低價而漏掉任何交易日"""
    now = datetime.now(TW_TZ)
    by_date = {}
    used_sources = []

    # 1. 先抓取 Yahoo Finance ^TWII 作為基底（只過濾無效 Close，絕不因缺 High/Low 刪日期）
    try:
        df = yf.download("^TWII", period="3mo", auto_adjust=False, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df is not None and "Close" in df.columns:
            df = df.dropna(subset=["Close"])
            for idx, row in df.iterrows():
                c = safe_float(row.get("Close"))
                if c is None or c <= 0:
                    continue
                h = safe_float(row.get("High"))
                l = safe_float(row.get("Low"))
                if h is None or h <= 0:
                    h = None
                if l is None or l <= 0:
                    l = None
                d_str = idx.strftime("%Y-%m-%d")
                by_date[d_str] = {
                    "date": d_str,
                    "high": round(h, 2) if h else None,
                    "low": round(l, 2) if l else None,
                    "close": round(c, 2),
                    "dayAvg": calc_day_avg(h, l)
                }
            if by_date:
                used_sources.append("Yahoo ^TWII")
    except Exception as e:
        print(f"yfinance ^TWII error: {e}")

    # 2. 用 TWSE 官方 MI_5MINS_HIST 覆蓋／補齊每日真實高低收
    twse_hits = 0
    try:
        for offset in [2, 1, 0]:
            y, m = now.year, now.month - offset
            if m <= 0:
                m += 12
                y -= 1
            url = f"https://www.twse.com.tw/rwd/zh/indicesReport/MI_5MINS_HIST?response=json&date={y}{m:02d}01"
            r = requests.get(url, headers=HEADERS, timeout=10)
            js = r.json()
            if js.get("stat") == "OK":
                for row in js.get("data", []):
                    parts = row[0].strip().split("/")
                    if len(parts) != 3:
                        continue
                    iso_date = f"{int(parts[0]) + 1911}-{parts[1].zfill(2)}-{parts[2].zfill(2)}"
                    c = safe_float(row[4])
                    if c is None or c <= 0:
                        continue
                    h = safe_float(row[2])
                    l = safe_float(row[3])
                    if h is None or h <= 0:
                        h = by_date.get(iso_date, {}).get("high")
                    if l is None or l <= 0:
                        l = by_date.get(iso_date, {}).get("low")
                    by_date[iso_date] = {
                        "date": iso_date,
                        "high": round(h, 2) if h else None,
                        "low": round(l, 2) if l else None,
                        "close": round(c, 2),
                        "dayAvg": calc_day_avg(h, l)
                    }
                    twse_hits += 1
            time.sleep(1.0)
    except Exception as e:
        print(f"TWSE MI_5MINS_HIST partial/skipped: {e}")

    if twse_hits > 0:
        used_sources.insert(0, "TWSE 官方 MI_5MINS_HIST")

    ordered = [by_date[d] for d in sorted(by_date.keys())]
    for i in range(len(ordered)):
        prev_c = ordered[i - 1]["close"] if i > 0 else ordered[i]["close"]
        ordered[i]["diff"] = round(ordered[i]["close"] - prev_c, 2)

    source_label = " + ".join(used_sources) if used_sources else "無資料源"
    return ordered[-30:], source_label


def fetch_twse_t86(date_iso):
    ymd = date_iso.replace("-", "")
    url = f"https://www.twse.com.tw/rwd/zh/fund/T86?response=json&date={ymd}&selectType=ALLBUT0999"
    result = {}
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        js = r.json()
        if js.get("stat") != "OK":
            return result
        fields = js.get("fields", [])
        code_idx = next((i for i, f in enumerate(fields) if "證券代號" in f), 0)
        f_ex_idx = next((i for i, f in enumerate(fields) if "外陸資買賣超股數" in f), -1)
        f_deal_idx = next((i for i, f in enumerate(fields) if "外資自營商買賣超股數" in f), -1)
        inst_idx = next((i for i, f in enumerate(fields) if "三大法人買賣超股數" in f), -1)
        if inst_idx == -1:
            return result

        for row in js.get("data", []):
            code = str(row[code_idx]).strip()
            f_shares = 0
            if f_ex_idx != -1:
                f_shares += safe_int(row[f_ex_idx])
            if f_deal_idx != -1:
                f_shares += safe_int(row[f_deal_idx])
            inst_shares = safe_int(row[inst_idx])
            result[code] = {
                "foreign": round(f_shares / 1000) if (f_ex_idx != -1 or f_deal_idx != -1) else None,
                "inst": round(inst_shares / 1000)
            }
    except Exception as e:
        print(f"TWSE T86 skipped ({date_iso}): {e}")
    return result


def fetch_tpex_insti(date_iso):
    slash_date = date_iso.replace("-", "/")
    url = f"https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date={slash_date}&response=json"
    result = {}
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        js = r.json()
        tables = js.get("tables", [])
        if not tables:
            return result
        t0 = tables[0]
        fields = t0.get("fields", [])
        code_idx = next((i for i, f in enumerate(fields) if "代號" in f), 0)
        f_total_idx = next((i for i, f in enumerate(fields) if ("外資及陸資" in f) and ("不含" not in f) and ("買賣超" in f or "淨買" in f)), -1)
        f_ex_idx = next((i for i, f in enumerate(fields) if ("外資及陸資" in f) and ("不含" in f) and ("買賣超" in f or "淨買" in f)), -1)
        f_deal_idx = next((i for i, f in enumerate(fields) if ("外資自營商" in f) and ("買賣超" in f or "淨買" in f)), -1)
        inst_idx = next((i for i, f in enumerate(fields) if "三大法人" in f and ("買賣超" in f or "合計" in f)), len(fields) - 1)

        for row in t0.get("data", []):
            code = str(row[code_idx]).strip()
            if f_total_idx != -1:
                f_shares = safe_int(row[f_total_idx])
                has_f = True
            elif f_ex_idx != -1 or f_deal_idx != -1:
                f_shares = (safe_int(row[f_ex_idx]) if f_ex_idx != -1 else 0) + (safe_int(row[f_deal_idx]) if f_deal_idx != -1 else 0)
                has_f = True
            else:
                f_shares = 0
                has_f = False

            inst_shares = safe_int(row[inst_idx])
            result[code] = {
                "foreign": round(f_shares / 1000) if has_f else None,
                "inst": round(inst_shares / 1000)
            }
    except Exception as e:
        print(f"TPEx insti skipped ({date_iso}): {e}")
    return result


def fetch_inst_with_date_fallback(candidate_dates):
    for d in candidate_dates:
        merged = {}
        merged.update(fetch_twse_t86(d))
        merged.update(fetch_tpex_insti(d))
        if merged:
            return merged, d
    return {}, None


def fetch_tdcc_weekly_and_update_history(target_codes):
    urls = [
        "https://opendata.tdcc.com.tw/getOD.ashx?id=1-5",
        "https://smart.tdcc.com.tw/opendata/getOD.ashx?id=1-5"
    ]
    csv_text = None
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=25)
            if r.ok and len(r.text) > 10000 and ("資料日期" in r.text[:200] or "," in r.text[:200]):
                r.encoding = "utf-8-sig"
                csv_text = r.text
                break
        except Exception as e:
            print(f"TDCC fetch failed ({url}): {e}")

    hist_path = os.path.join("data", "tdcc_history.json")
    tdcc_hist = {}
    if os.path.exists(hist_path):
        try:
            with open(hist_path, "r", encoding="utf-8") as f:
                tdcc_hist = json.load(f)
        except Exception:
            tdcc_hist = {}

    tdcc_date = None
    cur_week = {}

    if csv_text:
        reader = csv.reader(io.StringIO(csv_text))
        next(reader, None)
        for row in reader:
            if len(row) < 6:
                continue
            code = row[1].strip()
            if code not in target_codes:
                continue
            raw_d = row[0].strip()
            if not tdcc_date and len(raw_d) == 8 and raw_d.isdigit():
                tdcc_date = f"{raw_d[:4]}-{raw_d[4:6]}-{raw_d[6:8]}"
            level = safe_int(row[2])
            shares = safe_int(row[4])
            try:
                pct = float(row[5].strip())
            except Exception:
                pct = 0.0

            if code not in cur_week:
                cur_week[code] = {"r100Shares": 0, "r100Pct": 0.0, "m400Shares": 0, "m400Pct": 0.0}

            if 1 <= level <= 9:
                cur_week[code]["r100Shares"] += shares
                cur_week[code]["r100Pct"] += pct
            elif 12 <= level <= 15:
                cur_week[code]["m400Shares"] += shares
                cur_week[code]["m400Pct"] += pct

    if tdcc_date and cur_week:
        compact = {}
        for code, info in cur_week.items():
            compact[code] = {
                "r100": round(info["r100Shares"] / 1000),
                "r100Pct": round(info["r100Pct"], 2),
                "m400": round(info["m400Shares"] / 1000),
                "m400Pct": round(info["m400Pct"], 2)
            }
        tdcc_hist[tdcc_date] = compact
        sorted_weeks = sorted(tdcc_hist.keys())[-12:]
        tdcc_hist = {k: tdcc_hist[k] for k in sorted_weeks}
        os.makedirs("data", exist_ok=True)
        with open(hist_path, "w", encoding="utf-8") as f:
            json.dump(tdcc_hist, f, ensure_ascii=False, indent=2)
    elif tdcc_hist:
        tdcc_date = sorted(tdcc_hist.keys())[-1]

    if not tdcc_date or tdcc_date not in tdcc_hist:
        return {}, None, None

    prev_weeks = [d for d in sorted(tdcc_hist.keys()) if d < tdcc_date]
    prev_date = prev_weeks[-1] if prev_weeks else None
    prev_map = tdcc_hist.get(prev_date, {}) if prev_date else {}
    latest_map = tdcc_hist[tdcc_date]

    tdcc_out = {}
    for code, cur in latest_map.items():
        prev = prev_map.get(code)
        tdcc_out[code] = {
            "retail100Lots": cur["r100"],
            "retail100Pct": cur["r100Pct"],
            "retail100Diff": (cur["r100"] - prev["r100"]) if prev else None,
            "major400Lots": cur["m400"],
            "major400Pct": cur["m400Pct"],
            "major400Diff": (cur["m400"] - prev["m400"]) if prev else None
        }
    return tdcc_out, tdcc_date, prev_date


def extract_ticker_subdf(raw, yt):
    """安全從單檔或多檔 yfinance DataFrame 取出指定 ticker"""
    if raw is None or len(raw) == 0:
        return None
    if isinstance(raw.columns, pd.MultiIndex):
        lvl0 = raw.columns.get_level_values(0)
        if yt in lvl0:
            return raw[yt].copy()
        lvl1 = raw.columns.get_level_values(1)
        if yt in lvl1:
            return raw.xs(yt, axis=1, level=1).copy()
        return None
    return raw.copy()


def clean_daily_df(sub):
    if sub is None or "Close" not in sub.columns:
        return None
    sub = sub.dropna(subset=["Close"])
    sub = sub[sub["Close"] > 0]
    if "Volume" in sub.columns:
        sub["Volume"] = sub["Volume"].fillna(0)
    else:
        sub["Volume"] = 0
    return sub.tail(25) if len(sub) >= 2 else None


def fetch_all_stock_data():
    """分批抓取 114 檔個股日線與 5 分 K，並對漏抓個股自動單檔重試，避免限流漏資料"""
    ticker_items = []
    seen = set()
    for sec in SECTORS_CONFIG:
        for mkt, code, _ in sec["stocks"]:
            if code in seen:
                continue
            seen.add(code)
            yt = f"{code}.TW" if mkt == "tse" else f"{code}.TWO"
            ticker_items.append((code, yt))

    daily_map = {}
    intraday_map = {}
    latest_intraday_date = None
    batch_size = 25

    for i in range(0, len(ticker_items), batch_size):
        chunk = ticker_items[i:i + batch_size]
        yt_list = [yt for _, yt in chunk]

        # 日線批次抓
        try:
            daily_raw = yf.download(yt_list, period="3mo", group_by="ticker", auto_adjust=False, progress=False, threads=True)
            for code, yt in chunk:
                sub = clean_daily_df(extract_ticker_subdf(daily_raw, yt))
                if sub is not None:
                    daily_map[code] = sub
        except Exception as e:
            print(f"Daily batch {i} error: {e}")

        # 5 分 K 批次抓
        try:
            intraday_raw = yf.download(yt_list, period="5d", interval="5m", group_by="ticker", auto_adjust=False, progress=False, threads=True)
            for code, yt in chunk:
                sub5 = extract_ticker_subdf(intraday_raw, yt)
                if sub5 is None or "Close" not in sub5.columns:
                    continue
                sub5 = sub5.dropna(subset=["Open", "High", "Low", "Close"])
                if "Volume" in sub5.columns:
                    sub5["Volume"] = sub5["Volume"].fillna(0)
                else:
                    sub5["Volume"] = 0
                if len(sub5) > 0:
                    idx = sub5.index
                    sub5.index = idx.tz_localize("UTC").tz_convert(TW_TZ) if idx.tz is None else idx.tz_convert(TW_TZ)
                    d_max = sub5.index.max().strftime("%Y-%m-%d")
                    if latest_intraday_date is None or d_max > latest_intraday_date:
                        latest_intraday_date = d_max
                    intraday_map[code] = sub5
        except Exception as e:
            print(f"5m batch {i} error: {e}")

        time.sleep(0.8)

    # 對任何在批次中漏掉的個股，自動單檔補抓一次
    missed = [(code, yt) for code, yt in ticker_items if code not in daily_map]
    if missed:
        print(f"Retrying {len(missed)} missed tickers individually...")
        for code, yt in missed:
            try:
                single = yf.download(yt, period="3mo", auto_adjust=False, progress=False)
                sub = clean_daily_df(extract_ticker_subdf(single, yt))
                if sub is not None:
                    daily_map[code] = sub
            except Exception as e:
                print(f"Retry failed for {yt}: {e}")
            time.sleep(0.3)

    return daily_map, intraday_map, latest_intraday_date


def compute_sector_intraday_5m(sec_stocks, intraday_map, target_date):
    if not target_date:
        return [None] * len(SLOT_LABELS_5M)

    slot_signed = {lbl: 0.0 for lbl in SLOT_LABELS_5M}
    slot_amt = {lbl: 0.0 for lbl in SLOT_LABELS_5M}
    has_any_bar = {lbl: False for lbl in SLOT_LABELS_5M}

    for _, code, _ in sec_stocks:
        df5 = intraday_map.get(code)
        if df5 is None or len(df5) == 0:
            continue
        day_df = df5[df5.index.strftime("%Y-%m-%d") == target_date]
        if len(day_df) == 0:
            continue

        prev_c = None
        for ts, row in day_df.iterrows():
            o, h, l, c, v = float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"]), float(row["Volume"])
            if not all(math.isfinite(x) for x in [o, h, l, c, v]) or c <= 0:
                continue

            mins = ts.hour * 60 + ts.minute
            if mins < 540 or mins > 815:
                prev_c = c
                continue
            bucket_min = min(805, (mins // 5) * 5)
            lbl = f"{bucket_min // 60:02d}:{bucket_min % 60:02d}"
            if lbl not in slot_signed:
                prev_c = c
                continue

            amt_b = (c * v) / 1e8
            clv = ((c - l) - (h - c)) / (h - l) if h > l else 0.0
            ref = prev_c if (prev_c and prev_c > 0) else o
            body_dir = max(-1.0, min(1.0, ((c - ref) / ref) / 0.004)) if ref > 0 else 0.0
            pressure = 0.55 * clv + 0.45 * body_dir

            slot_signed[lbl] += amt_b * pressure
            slot_amt[lbl] += amt_b
            has_any_bar[lbl] = True
            prev_c = c

    active_vals = [abs(slot_signed[lbl]) for lbl in SLOT_LABELS_5M if has_any_bar[lbl] and slot_amt[lbl] > 0]
    if not active_vals:
        return [None] * len(SLOT_LABELS_5M)

    sorted_abs = sorted(active_vals)
    scale_ref = max(sorted_abs[int(len(sorted_abs) * 0.85)], 0.05)

    scores = []
    for lbl in SLOT_LABELS_5M:
        if not has_any_bar[lbl]:
            scores.append(None)
        else:
            val = max(-100, min(100, round((slot_signed[lbl] / scale_ref) * 100)))
            scores.append(int(val))
    return scores


def load_previous_stock_cache():
    """讀取舊版 market_data.json 作為單檔斷線保護，避免單檔 API 異常時整檔消失"""
    cache = {}
    path = os.path.join("data", "market_data.json")
    if not os.path.exists(path):
        return cache
    try:
        with open(path, "r", encoding="utf-8") as f:
            old = json.load(f)
        for sec in old.get("sectors", []):
            for st in sec.get("stocks", []):
                if st.get("code"):
                    cache[st["code"]] = st
    except Exception:
        pass
    return cache


def main():
    history_30d, taiex_source = fetch_taiex_30d()
    if not history_30d:
        raise RuntimeError("無法取得加權指數歷史收盤資料")

    latest_taiex = history_30d[-1]
    latest_date = latest_taiex["date"]
    prev_close = history_30d[-2]["close"] if len(history_30d) >= 2 else latest_taiex["close"]
    taiex_pct = round((latest_taiex["diff"] / prev_close) * 100, 2) if prev_close else 0.0
    today_avg = latest_taiex.get("dayAvg")

    inst_candidates = [h["date"] for h in reversed(history_30d[-3:])]
    inst_map, inst_date = fetch_inst_with_date_fallback(inst_candidates)

    target_codes = {code for sec in SECTORS_CONFIG for _, code, _ in sec["stocks"]}
    tdcc_map, tdcc_date, tdcc_prev_date = fetch_tdcc_weekly_and_update_history(target_codes)

    prev_stock_cache = load_previous_stock_cache()
    daily_map, intraday_map, intraday_date = fetch_all_stock_data()
    effective_intraday_date = latest_date if intraday_date == latest_date else (intraday_date or latest_date)

    sectors_out = []
    for sec in SECTORS_CONFIG:
        sec_daily_turnover = {}
        stocks_out = []

        for mkt, code, name in sec["stocks"]:
            df = daily_map.get(code)
            inst_info = inst_map.get(code, {})
            tdcc_info = tdcc_map.get(code, {})

            if df is None or len(df) < 2:
                # 單檔保護：即使單檔抓失敗仍保留上次收盤，絕不讓個股從清單消失
                old_st = prev_stock_cache.get(code)
                if old_st:
                    stocks_out.append({
                        **old_st,
                        "ex": mkt,
                        "name": name,
                        "foreignNetLots": inst_info.get("foreign", old_st.get("foreignNetLots")),
                        "instNetLots": inst_info.get("inst", old_st.get("instNetLots")),
                        "retail100Lots": tdcc_info.get("retail100Lots", old_st.get("retail100Lots")),
                        "retail100Pct": tdcc_info.get("retail100Pct", old_st.get("retail100Pct")),
                        "retail100Diff": tdcc_info.get("retail100Diff", old_st.get("retail100Diff")),
                        "major400Lots": tdcc_info.get("major400Lots", old_st.get("major400Lots")),
                        "major400Pct": tdcc_info.get("major400Pct", old_st.get("major400Pct")),
                        "major400Diff": tdcc_info.get("major400Diff", old_st.get("major400Diff"))
                    })
                continue

            closes = df["Close"].tolist()
            vols = df["Volume"].tolist()
            dates = [idx.strftime("%Y-%m-%d") for idx in df.index]

            for i in range(len(closes)):
                c_val, v_val = float(closes[i]), float(vols[i])
                if not (math.isfinite(c_val) and math.isfinite(v_val)):
                    continue
                d_str = dates[i]
                sec_daily_turnover[d_str] = sec_daily_turnover.get(d_str, 0.0) + (c_val * v_val) / 1e8

            last_close = round(float(closes[-1]), 2)
            prev_c = round(float(closes[-2]), 2)
            chg_val = round(last_close - prev_c, 2)
            chg_pct = round((chg_val / prev_c) * 100, 2) if prev_c else 0.0
            last_amt_b = round((last_close * float(vols[-1])) / 1e8, 2)

            stocks_out.append({
                "ex": mkt,
                "code": code,
                "name": name,
                "close": last_close,
                "prevClose": prev_c,
                "chg": chg_val,
                "chgPct": chg_pct,
                "turnoverBillion": last_amt_b,
                "foreignNetLots": inst_info.get("foreign", None),
                "instNetLots": inst_info.get("inst", None),
                "retail100Lots": tdcc_info.get("retail100Lots", None),
                "retail100Pct": tdcc_info.get("retail100Pct", None),
                "retail100Diff": tdcc_info.get("retail100Diff", None),
                "major400Lots": tdcc_info.get("major400Lots", None),
                "major400Pct": tdcc_info.get("major400Pct", None),
                "major400Diff": tdcc_info.get("major400Diff", None)
            })

        sorted_dates = sorted(sec_daily_turnover.keys())
        turnovers = [sec_daily_turnover[d] for d in sorted_dates]
        if not turnovers:
            continue

        today_amt = round(turnovers[-1], 2)
        prev4_sum = round(sum(turnovers[-5:-1]), 2) if len(turnovers) >= 5 else round(sum(turnovers[:-1]), 2)
        avg5 = sum(turnovers[-5:]) / min(5, len(turnovers))
        avg20 = sum(turnovers[-20:]) / min(20, len(turnovers))
        accel_y = round(avg5 - avg20, 2)

        intraday_scores = compute_sector_intraday_5m(sec["stocks"], intraday_map, effective_intraday_date)

        sectors_out.append({
            "id": sec["id"],
            "name": sec["name"],
            "market": sec["market"],
            "turnoverBillion": today_amt,
            "avg5": round(avg5, 2),
            "avg20": round(avg20, 2),
            "prev4Sum": prev4_sum,
            "y": accel_y,
            "intraday5m": intraday_scores,
            "stocks": stocks_out
        })

    avg_all_today = sum(s["turnoverBillion"] for s in sectors_out) / len(sectors_out) if sectors_out else 1.0
    for s in sectors_out:
        s["x"] = round(((s["turnoverBillion"] - avg_all_today) / avg_all_today) * 100, 1)

    output = {
        "generatedAt": datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "dataDate": latest_date,
        "instDate": inst_date,
        "tdccDate": tdcc_date,
        "tdccPrevDate": tdcc_prev_date,
        "intradayDate": effective_intraday_date,
        "intradaySlots": SLOT_LABELS_5M,
        "taiexSource": taiex_source,
        "taiex": {
            "close": latest_taiex["close"],
            "high": latest_taiex.get("high"),
            "low": latest_taiex.get("low"),
            "diff": latest_taiex["diff"],
            "pct": taiex_pct,
            "todayAvg": today_avg,
            "todayAvgSource": "((最高-最低)/2)+最低" if today_avg is not None else "無高低價資料"
        },
        "history30d": history_30d,
        "sectors": sectors_out
    }

    os.makedirs("data", exist_ok=True)
    with open("data/market_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Updated data/market_data.json ({latest_date}, {len(sectors_out)} sectors, {len(daily_map)}/{len(target_codes)} live stocks)")


if __name__ == "__main__":
    main()
