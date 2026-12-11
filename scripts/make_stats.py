"""한국산업인력공단 종목별 필기·실기 응시/합격 집계(wooaGosa/stats/passrate.json)를 가져와 data/stats.json 생성
원자료: 공공데이터포털 15089380
"""
import json
from datetime import date
from pathlib import Path

BASE = Path(__file__).parent.parent
SRC = BASE.parent / "wooahouse" / "wooaGosa" / "stats" / "passrate.json"

raw = json.loads(SRC.read_text(encoding="utf-8"))
years = sorted({y for v in raw.values() for y in v["y"]})
stats = {"asof": str(date.today()), "years": years, "exams": raw}
(BASE / "data").mkdir(exist_ok=True)
(BASE / "data" / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(BASE / "docs" / "data").mkdir(parents=True, exist_ok=True)
(BASE / "docs" / "data" / "passrate.json").write_text(
    json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("종목", len(raw), "연도", years[0], "~", years[-1])
