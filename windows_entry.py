"""Taşınabilir Windows paneli ve yerel paket testi."""
import os
import sys
import tkinter as tk
from pathlib import Path

from travian.dashboard import analyze
from travian.gui import Panel
from travian.storage import test_document


def main():
    home = Path(os.environ["LOCALAPPDATA"])
    bundled = Path(__file__).resolve().parent / "ms-playwright"
    browsers = bundled if bundled.is_dir() else home / "ms-playwright"
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(browsers))
    if len(sys.argv) == 3 and sys.argv[1] == "--package-test":
        from package_checks import run
        raise SystemExit(run(Path(sys.argv[2])))
    if len(sys.argv) == 4 and sys.argv[1] == "--package-check-reopen":
        from test_acceptance301 import reopened_experiences
        reopened_experiences(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    root = tk.Tk()
    if "--ocr-test" in sys.argv:
        root.withdraw()
        from travian.capture import recognize
        from travian.spatial import match
        result = recognize(0, 0, test_width=1280)
        field = recognize(0, 0, test_width=2560, layout=True)
        image = tk.PhotoImage(master=root, data=field["png"], format="png")
        size = (image.width(), image.height())
        root.destroy()
        if size != (2560, 1392) or match(field)[0].get("net_hourly3") != "1320":
            raise SystemExit(1)
        if match(result)[0].get("stock0") != "1250":
            raise SystemExit(1)
        return
    if "--test" in sys.argv:
        root.withdraw()
        try:
            panel = Panel(root, ":memory:")
            panel.render(analyze(panel.values()))
            from travian.army import Army, Force, Request
            from travian.army_planner import optimize
            panel.show(10)
            e=panel.economic.scenario(panel.army.vars["sites"].get())
            army=Army(e,(Force("gauls-1",0,0,0,True,0,"Paket","SYNTHETIC"),))
            if optimize(army,Request("gauls-1",1))["rows"][0]["reached"] is None:
                raise ValueError("Paket eğitim testi başarısız.")
            from travian.simulator import Permissions, Simulator, sample_economy, supported_training
            from travian.robot import Controller,Mode,State
            panel.show(11)
            robot=Controller(Simulator(sample_economy()),Mode.AUTONOMOUS_SIMULATION)
            if robot.run()!=State.COMPLETED or not robot.completed:
                raise ValueError("Yerel robot doğrulanamadı.")
            roman=sample_economy(True,tribe="Roma",expanded=True)
            local=Simulator(roman,training_enabled=True,training_roster=supported_training("Roma"))
            roman_robot=Controller(local,Mode.AUTONOMOUS_SIMULATION,Permissions(training=True),
                                   strategy=("Saldırı odaklı gelişim",None))
            if roman_robot.run()!=State.COMPLETED or not local.trained:
                raise ValueError("Roma yerel eğitim doğrulaması başarısız.")
            from travian.account_example import example_scheduler
            account = example_scheduler(2, chromium=True, settlement=True)
            try:
                count = sum(len(village.candidates) for village in account.villages.values()) + 1
                for _ in range(count + 1):
                    account.step()
                if account.state != "Tamamlandı" or len(account.finished) != count or len(account.villages) != 3:
                    raise ValueError(f"Paket Chromium hesap işlemleri • {account.state} • "
                                     f"{len(account.finished)}/{count} • {account.reason}")
            finally:
                account.selector.close()
            panel.screen.show()
            panel.screen.window.withdraw()
            root.update_idletasks()
            panel.screen.close()
            for file in ("koy.html", "alan.html"):
                if not test_document(file).strip():
                    raise ValueError("Yerel test sayfası boş.")
        finally:
            root.destroy()
        return
    directory = home / "TravianBeta"
    directory.mkdir(exist_ok=True)
    Panel(root, directory / "panel.sqlite3")
    root.mainloop()


if __name__ == "__main__":
    main()
