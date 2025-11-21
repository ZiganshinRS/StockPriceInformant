import tkinter as tk
from tkinter import simpledialog, messagebox

class AddTickerDialog(simpledialog.Dialog):
    def body(self, master):
        tk.Label(master, text="Тикер:").grid(row=0, column=0, sticky="e", pady=3)
        tk.Label(master, text="Цена покупки:").grid(row=1, column=0, sticky="e", pady=3)
        tk.Label(master, text="Целевая цена:").grid(row=2, column=0, sticky="e", pady=3)

        self.ticker = tk.StringVar()
        self.purchase = tk.StringVar()
        self.target = tk.StringVar()

        tk.Entry(master, textvariable=self.ticker).grid(row=0, column=1, pady=3)
        tk.Entry(master, textvariable=self.purchase).grid(row=1, column=1, pady=3)
        tk.Entry(master, textvariable=self.target).grid(row=2, column=1, pady=3)
        return master

    def validate(self):
        if not self.ticker.get().strip():
            messagebox.showerror("Ошибка", "Введите тикер")
            return False
        try:
            float(self.purchase.get())
            float(self.target.get())
            return True
        except:
            messagebox.showerror("Ошибка", "Введите корректные числа")
            return False

    def apply(self):
        self.result = {
            "ticker": self.ticker.get().strip().upper(),
            "purchase": float(self.purchase.get()),
            "target": float(self.target.get())
        }

class EditTickerDialog(simpledialog.Dialog):
    def __init__(self, parent, ticker, purchase, target):
        self.ticker_value = ticker
        self.purchase_value = purchase
        self.target_value = target
        super().__init__(parent, title=f"Редактировать {ticker}")

    def body(self, master):
        tk.Label(master, text="Тикер:").grid(row=0, column=0, sticky="e", pady=3)
        tk.Label(master, text="Цена покупки:").grid(row=1, column=0, sticky="e", pady=3)
        tk.Label(master, text="Целевая цена:").grid(row=2, column=0, sticky="e", pady=3)

        self.ticker = tk.StringVar(value=self.ticker_value)
        self.purchase = tk.StringVar(value=str(self.purchase_value))
        self.target = tk.StringVar(value=str(self.target_value))

        tk.Entry(master, textvariable=self.ticker, state="disabled").grid(row=0, column=1, pady=3)
        tk.Entry(master, textvariable=self.purchase).grid(row=1, column=1, pady=3)
        tk.Entry(master, textvariable=self.target).grid(row=2, column=1, pady=3)
        return master

    def validate(self):
        try:
            float(self.purchase.get())
            float(self.target.get())
            return True
        except:
            messagebox.showerror("Ошибка", "Введите корректные числа")
            return False

    def apply(self):
        self.result = {
            "purchase": float(self.purchase.get()),
            "target": float(self.target.get())
        }
