import argparse
import sqlite3
from datetime import timedelta
from pathlib import Path

from .advice import compare, recommend
from .storage import load, save
from .search import expand


def main():
    parser = argparse.ArgumentParser(description="Travian AI Assistant")
    parser.add_argument("file", nargs="?")
    parser.add_argument("--budget", type=int, help="Altın üst sınırı")
    parser.add_argument("--db", help="İsteğe bağlı SQLite kayıt dosyası")
    parser.add_argument("--detail", action="store_true", help="İş zamanlarını göster")
    parser.add_argument("--auto", action="store_true", help="Standart Galya 3x sıralarını üret")
    args = parser.parse_args()
    try:
        default = "gaul.json" if args.auto else "example.json"
        data = load(args.file or Path(__file__).resolve().parent.parent / default)
        if "route" in data and not args.auto:
            parser.error("Galya profili için --auto kullanın")
        budget = data["budget"] if args.budget is None else args.budget
        if args.auto:
            data = expand(data, budget)
        rows, errors = compare(data)
        best = recommend(rows, budget)
        lines = [data["profile"], data["source"], "Tahmini varış süresi ve ek altın"]
        if args.auto:
            lines.append(f"{len(rows)} geçerli, {len(errors)} hesaplanamadı. İlk 5 ve altınsız en iyi plan")
        show = rows[:5] if args.auto else rows
        free = recommend(rows, 0)
        if args.auto and free and free not in show:
            show.append(free)
        for row in show:
            elapsed = str(timedelta(seconds=row.seconds)).replace(" days,", " gün").replace(" day,", " gün")
            lines.append(f"{row.name}  {elapsed}  {row.gold} altın")
            if args.detail:
                lines.extend("  " + entry for entry in row.timeline)
        failures = list(errors.items())
        lines.extend(f"{k} hesaplanamadı — {v}" for k, v in (failures[:3] if args.auto else failures))
        lines.append(f"{budget} altın sınırında öneri — " + (best.name if best else "Uygun plan yok"))
        report = "\n".join(lines)
        print(report)
        if args.db:
            save(args.db, data, report)
        return 0 if best else 1
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, OverflowError) as exc:
        parser.error(f"Girdi veya kayıt hatası — {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
