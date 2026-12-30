"""Yalnız depodaki sentetik karşılaştırma kümesini okur."""
import json
from pathlib import Path
from travian.frames import Source, Page, queue_details
from travian.spatial import building_sites

ROOT = Path(__file__).parent / "synthetic"


def measure(case):
    result = dict(file=case["file"],expected_page=case["page"],expected=case["expected"])
    actual = {}
    try:
        frame = Source("Dosya",ROOT/case["file"]).read(("Sentetik","Test","Ölçüm"))
        result["page"] = frame.page.name
        result["resolution"] = frame.resolution
        actual.update(frame.analysis[0])
        if frame.page == Page.VILLAGE_CENTER:
            for p,s in building_sites(frame.ocr["lines"]).items():
                actual[f"site.{p}"] = f"{s['kind']} {s['level']}"
        for k,v in queue_details(frame).items():
            actual[k] = str(v) if k=="target" else v["end"][11:19]
    except (ValueError,OSError) as exc:
        result["error"] = str(exc)
    expected = case["expected"]
    result.update(actual=actual,correct=sorted(k for k,x in expected.items() if actual.get(k)==x),
                  missing=sorted(expected.keys()-actual.keys()),
                  wrong=sorted(k for k in actual.keys() & expected.keys() if actual[k]!=expected[k]),
                  extra=sorted(actual.keys()-expected.keys()))
    return result


if __name__ == "__main__":
    cases = json.loads((ROOT/"cases.json").read_text(encoding="utf8"))
    rows = [measure(case) for case in cases]
    counts = {k:sum(len(row[k]) for row in rows) for k in ("correct","missing","wrong","extra")}
    counts["pages"] = sum(r.get("page")==r["expected_page"] for r in rows)
    print(json.dumps(dict(synthetic=True,counts=counts,rows=rows),ensure_ascii=False,indent=2))
