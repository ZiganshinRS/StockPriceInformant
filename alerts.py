from plyer import notification
from playsound import playsound
from config import SOUND_FILE

def show_alert(ticker, last, target):
    try:
        notification.notify(
            title=f"{ticker} близок к цели!",
            message=f"Цена: {last}, цель: {target}",
            timeout=5
        )
    except:
        pass

    if SOUND_FILE:
        try:
            playsound(SOUND_FILE, block=False)
        except:
            pass
