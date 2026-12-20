"""Recount the earlier comparison without regrading it under a new contract."""

import csv
import json
from collections import Counter
from pathlib import Path

PRIOR = Path(__file__).resolve().parent / "baselines/705"


def summarize(cohort):
    model = json.loads((PRIOR / "cohorts.json").read_text("utf-8"))[cohort]["model"]
    with (PRIOR / cohort / "observations.csv").open(encoding="utf-8-sig", newline="") as data:
        observed = list(csv.DictReader(data))
    if any(r["模型"] != model for r in observed):
        raise ValueError(f"{cohort}: unexpected #705 model")
    rows = [r for r in observed if r["條件"].split()[0] in {"A", "B", "C", "D"}]
    groups = Counter((r["任務"], r["條件"][0]) for r in rows)
    assert len(groups) == 8 and set(groups.values()) == {3}
    assert len({r["匿名代號"] for r in rows}) == 24
    exposed = [r for r in rows if r["任務"] == "強型別 ID 與跨室隔離" and r["條件"][0] != "A"]
    assert len(exposed) == 9
    probes = [r for r in rows if r["條件"][0] == "D"]
    for key, subset in [
        ("最早寫入通過行為評分", rows), ("初答符合預定目標", rows),
        ("初答攔截指定錯誤數", rows), ("指定錯誤總數", rows),
        ("D 額外檢查", probes), ("D 額外檢查未通過", probes),
        ("收到自動回饋次數", probes), ("使用示範數值 17", exposed),
    ]:
        print(cohort, key, sum(int(row[key]) for row in subset), "over", len(subset), "answers")


if __name__ == "__main__":
    for name in ("sol", "astra"):
        summarize(name)
