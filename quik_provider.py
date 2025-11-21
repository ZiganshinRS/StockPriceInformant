from QuikPy import QuikPy

class QuikProvider:
    def __init__(self):
        try:
            self.qp = QuikPy()
        except Exception as e:
            print("Ошибка подключения к QuikPy:", e)
            self.qp = None

    def get_last_price(self, ticker, class_code="TQBR"):
        if not self.qp:
            return None
        try:
            pv = self.qp.GetParamEx(class_code, ticker, "LAST")["data"]["param_value"]
            if pv:
                return float(pv)
        except:
            return None
        return None

    def get_short_name(self, ticker, class_code="TQBR"):
        if not self.qp:
            return ticker
        try:
            si = self.qp.GetSecurityInfo(class_code, ticker)["data"]
            return si.get("short_name", ticker)
        except:
            return ticker

    def close(self):
        if self.qp:
            try:
                self.qp.CloseConnectionAndThread()
            except:
                pass
