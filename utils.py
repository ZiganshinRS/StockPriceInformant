import json
import os
from config import WATCHLIST_FILE

def fmt_price(value):
    try:
        return "{:,.2f}".format(float(value)).replace(",", " ")
    except:
        return "-"

def fmt_percent(val):
    try:
        return f"{abs(val):.2f}%"  # всегда положительное число
    except:
        return "-"

def load_watchlist():
    if not os.path.exists(WATCHLIST_FILE):
        save_watchlist({})
        return {}
    try:
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return {}
            for ticker, v in list(data.items()):
                if isinstance(v, (int, float)):
                    data[ticker] = {"target": float(v), "purchase": float(v)}
                elif isinstance(v, dict):
                    data[ticker] = {
                        "target": float(v.get("target", 0)),
                        "purchase": float(v.get("purchase", 0)),
                    }
                else:
                    data[ticker] = {"target": 0.0, "purchase": 0.0}
            return data
    except Exception as e:
        print("Ошибка чтения watchlist.json:", e)
        return {}

def save_watchlist(watchlist):
    try:
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(watchlist, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Ошибка записи watchlist.json:", e)
