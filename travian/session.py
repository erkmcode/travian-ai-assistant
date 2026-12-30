"""Çevrimdışı tarayıcı oturumu ve değişen verilerin planlayıcıya aktarımı."""
from .collector import open_local, read_pages
from .planning import calculate, strategy, describe


def monitor(commands, events, stop, headless=False):
    from queue import Empty
    from datetime import datetime, timedelta
    from time import monotonic
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser, page = open_local(p, headless)
            try:
                events.put(("ready", "Yerel Chromium hazır"))
                deadline = 0
                previous = None
                periodic = False
                while not stop.is_set():
                    try:
                        command = commands.get(timeout=0.25)
                    except Empty:
                        page.wait_for_timeout(15)
                        if page.is_closed():
                            break
                        if not periodic or monotonic() < deadline:
                            continue
                        command = "refresh"
                    if stop.is_set():
                        break
                    periodic |= command == "start"
                    events.put(("status", "Yerel sayfalar okunuyor…"))
                    values = read_pages(page)
                    stamp = datetime.now().astimezone()
                    if values != previous:
                        report = calculate(values, stamp)
                        try:
                            report["reference"] = strategy(values, stamp)["best"]
                        except (ValueError, KeyError):
                            pass
                        previous = values
                    else:
                        report["arrival"] = (stamp + timedelta(seconds=report["best"].seconds)).strftime("%d.%m.%Y  %H:%M:%S")
                    events.put(("data", (values, stamp.isoformat(" ", timespec="seconds"),
                                         describe(values, report), periodic)))
                    deadline = monotonic() + 30
            finally:
                browser.close()
    except ImportError:
        events.put(("error", "Playwright eksik. BASLAT.bat --kur çalıştırın."))
    except ValueError as exc:
        events.put(("error", str(exc)))
    except Exception:
        events.put(("error", "Yerel tarayıcı veya sayfa okunamadı. Kurulumu ve açık pencereyi denetleyin."))
    finally:
        events.put(("end", None))
