import threading
import time
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox
from playsound import playsound
from plyer import notification
import requests
import pystray
from PIL import Image, ImageDraw, ImageFont

from config import UPDATE_INTERVAL_MIN, THRESHOLD
from utils import load_watchlist, save_watchlist, fmt_price, fmt_percent
from quik_provider import QuikProvider
from ui_dialogs import AddTickerDialog, EditTickerDialog

# ----------------------------
# Настройки Telegram
# ----------------------------
TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID = ""
SOUND_FILE = None


def show_alert(ticker, last_price, target_price):
    """Локальное уведомление и Telegram"""
    try:
        notification.notify(
            title=f"{ticker} близок к цели!",
            message=f"Цена: {last_price}, цель: {target_price}",
            timeout=5
        )
    except:
        pass

    if SOUND_FILE:
        try:
            playsound(SOUND_FILE, block=False)
        except:
            pass
    else:
        from tkinter import Tk
        Tk().bell()

    try:
        percent_diff = abs(last_price / target_price - 1) * 100
        if percent_diff <= 5:
            msg = f"{ticker}: последняя цена {last_price} близка к цели {target_price} ({percent_diff:.2f}%)"
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
            payload = {"chat_id": TELEGRAM_CHAT_ID, "text": msg}
            requests.post(url, data=payload, timeout=5)
    except Exception as e:
        print("Ошибка отправки Telegram:", e)


class StockApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Stock Price Informant")
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)

        self.running = True
        self.next_update_time = datetime.now() + timedelta(minutes=UPDATE_INTERVAL_MIN)

        self.watchlist = load_watchlist()
        self.qp = QuikProvider()
        self.ticker_info = {t: {"name": self.qp.get_short_name(t)} for t in self.watchlist}

        self.create_ui()
        self.create_tray_icon()

        threading.Thread(target=self.update_quotes_loop, daemon=True).start()
        self.update_progress()

    # ----------------------------
    # UI
    # ----------------------------
    def create_ui(self):
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=5)

        # Панель прогресса и кнопок на одном уровне
        self.progress = ttk.Progressbar(top, orient="horizontal", length=400, mode="determinate")
        self.progress.pack(side="left", padx=(0, 10), pady=5)

        self.timer_label = tk.Label(top, text="")
        self.timer_label.pack(side="left", padx=10)

        btn_frame = tk.Frame(top)
        btn_frame.pack(side="right", pady=5)
        tk.Button(btn_frame, text="Добавить акцию", command=self.add_new_ticker).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Удалить акцию", command=self.delete_ticker).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Редактировать акцию", command=self.edit_ticker).pack(side="left", padx=5)


        # Таблица ниже
        self.tree = ttk.Treeview(
            self.root,
            columns=("ticker", "name", "purchase", "last", "target", "percent", "status"),
            show="headings", height=15
        )

        headers = [
            ("ticker", "Тикер", 80, "w"),
            ("name", "Название", 180, "w"),
            ("purchase", "Покупка", 110, "center"),
            ("last", "Последняя", 110, "center"),
            ("target", "Цель", 110, "center"),
            ("percent", "% до цели", 110, "center"),
            ("status", "Статус", 120, "center"),
        ]

        for col, title, w, align in headers:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=w, anchor=align)

        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        # Начальные строки
        for ticker, info in self.watchlist.items():
            name = self.ticker_info.get(ticker, {}).get("name", ticker)
            self.tree.insert("", "end", iid=ticker, values=(
                ticker, name, fmt_price(info["purchase"]), "-", fmt_price(info["target"]), "-", "-"
            ))

    # ----------------------------
    # Добавление, удаление, редактирование
    # ----------------------------
    def add_new_ticker(self):
        dlg = AddTickerDialog(self.root, "Добавить акцию")
        if not hasattr(dlg, "result") or not dlg.result:
            return
        t = dlg.result["ticker"]
        purchase = dlg.result["purchase"]
        target = dlg.result["target"]
        name = self.qp.get_short_name(t)
        self.ticker_info[t] = {"name": name}
        self.watchlist[t] = {"purchase": purchase, "target": target}
        save_watchlist(self.watchlist)
        if t in self.tree.get_children(): self.tree.delete(t)
        self.tree.insert("", "end", iid=t, values=(t, name, fmt_price(purchase), "-", fmt_price(target), "-", "-"))

    def delete_ticker(self):
        sel = self.tree.selection()
        if not sel: return
        t = sel[0]
        if messagebox.askyesno("Удаление", f"Удалить {t}?"):
            self.tree.delete(t)
            self.watchlist.pop(t, None)
            self.ticker_info.pop(t, None)
            save_watchlist(self.watchlist)

    def edit_ticker(self):
        sel = self.tree.selection()
        if not sel: return
        t = sel[0]
        info = self.watchlist[t]
        dlg = EditTickerDialog(self.root, t, info["purchase"], info["target"])
        if not hasattr(dlg, "result") or not dlg.result: return
        self.watchlist[t]["purchase"] = dlg.result["purchase"]
        self.watchlist[t]["target"] = dlg.result["target"]
        save_watchlist(self.watchlist)

    # ----------------------------
    # Прогресс
    # ----------------------------
    def update_progress(self):
        now = datetime.now()
        total = UPDATE_INTERVAL_MIN * 60
        left = max((self.next_update_time - now).total_seconds(), 0)
        percent = 100 * (1 - left / total) if total else 100
        self.progress["value"] = percent
        m, s = divmod(int(left), 60)
        self.timer_label.config(text=f"{s} сек")
        self.root.after(1000, self.update_progress)

    # ----------------------------
    # Фоновое обновление котировок
    # ----------------------------
    def update_quotes_loop(self):
        while self.running:
            try:
                rows = []
                for ticker, info in self.watchlist.items():
                    last = self.qp.get_last_price(ticker)
                    purchase = info["purchase"]
                    target = info["target"]
                    name = self.ticker_info.get(ticker, {}).get("name", ticker)
                    if last is None:
                        percent_str = "-"
                        percent_val = float("inf")
                    else:
                        percent_val = abs(last / target - 1) * 100
                        percent_str = fmt_percent(percent_val)
                    status = "-"
                    if last is not None and abs(last - target) / target <= THRESHOLD:
                        status = "Вблизи цели!"
                        show_alert(ticker, last, target)
                    rows.append((percent_val, ticker, name, fmt_price(purchase),
                                 fmt_price(last) if last is not None else "-", fmt_price(target),
                                 percent_str, status, purchase, last))
                rows.sort(key=lambda x: x[0], reverse=False)
                self.root.after(0, self.update_tree_sorted, rows)
                self.next_update_time = datetime.now() + timedelta(minutes=UPDATE_INTERVAL_MIN)
                time.sleep(UPDATE_INTERVAL_MIN * 60)
            except Exception as e:
                print("Ошибка в цикле обновления:", e)
                time.sleep(5)

    # ----------------------------
    # Обновление таблицы
    # ----------------------------
    def update_tree_sorted(self, rows):
        for i in self.tree.get_children(): self.tree.delete(i)
        for perc, ticker, name, purchase_f, last_f, target_f, percent_str, status, purchase_val, last_val in rows:
            self.tree.insert("", "end", iid=ticker, values=(ticker, name, purchase_f, last_f, target_f, percent_str, status))
            if status == "Вблизи цели!":
                tag = ("near",)
            elif last_val is not None and last_val > purchase_val:
                tag = ("profit",)
            elif last_val is not None and last_val < purchase_val:
                tag = ("loss",)
            else:
                tag = ("normal",)
            self.tree.item(ticker, tags=tag)
        self.tree.tag_configure("near", background="#d1ffd1", foreground="green")
        self.tree.tag_configure("profit", background="#d1ffd1")
        self.tree.tag_configure("loss", background="#ffd1d1")
        self.tree.tag_configure("normal", background="white")

    # ----------------------------
    # Системный трей
    # ----------------------------
    def create_tray_icon(self):
        """
        Создает иконку в системном трее с использованием PNG-файла.
        """
        try:
            # Загружаем PNG-иконку
            icon_image = Image.open("icon.png")  # укажите путь к вашему PNG
        except Exception as e:
            print("Ошибка загрузки иконки PNG:", e)
            # Фолбек — простой синий квадрат
            size = 64
            icon_image = Image.new("RGB", (size, size), "blue")

        # Меню для иконки
        menu = pystray.Menu(
            pystray.MenuItem("Открыть", self.show_window),
            pystray.MenuItem("Выход", self.exit_app)
        )

        # Создаем иконку pystray
        self.icon = pystray.Icon("stock_app", icon_image, "StockWatcher Quik", menu)

        # Запускаем в отдельном потоке, чтобы не блокировать основной GUI
        threading.Thread(target=self.icon.run, daemon=True).start()

    def hide_window(self):
        self.root.withdraw()

    def show_window(self):
        self.root.deiconify()
        self.root.lift()

    def exit_app(self):
        self.running = False
        try: self.qp.close()
        except: pass
        try: self.icon.stop()
        except: pass
        self.root.quit()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    StockApp().run()
