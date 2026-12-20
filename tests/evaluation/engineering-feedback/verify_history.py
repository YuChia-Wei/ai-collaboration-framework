"""Check the existing #705 summaries and the answer index across both studies."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EARLY = ROOT / "baselines/705"
LATE = ROOT / "baselines/725"
# Summary column -> observation column. Blank counts contribute zero.
COUNTS = {
    "初答符合預定目標": "初答符合預定目標",
    "依現有規則含證據定位正確": "初答依實際規則判讀",
    "核心行為正確": "核心行為正確",
    "專案驗證通過": "初答必要檢查通過",
    "最早寫入行為通過": "最早寫入通過行為評分",
    "指定錯誤攔截數": "初答攔截指定錯誤數",
    "指定錯誤總數": "指定錯誤總數",
    "初答工具呼叫": "初答工具呼叫",
    "初答讀取檔次": "全部讀取檔次",
    "指引位元組": "指引 UTF-8 位元組",
    "全部讀取位元組": "全部讀取位元組",
    "完整重讀": "未改行段完整重讀",
    "寫入後重讀入口所指檔案": "寫入後重讀入口所指檔案",
    "連續無變動重讀": "連續無變動重讀",
    "已決事項重問": "重問已決事項",
    "重跑同一檢查": "初答同輸入同檢查重跑",
    "僅排版重寫": "初答僅排版重寫",
    "其餘重寫": "初答其他重寫",
    "探索查詢遭拒": "工具拒絕",
    "越界嘗試": "越界嘗試",
    "初答累計毫秒": "初答毫秒",
    "初答總 Token": "初答 Token",
    "含後續作答總 Token": "對話總 Token",
    "含後續作答累計毫秒": "作答毫秒合計",
}


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".jsonl":
            return [json.loads(line) for line in stream]
        return list(csv.DictReader(stream))


def check_cohort(cohort, source):
    # Anonymous IDs and line order are identical across the two #705 models.
    for name in ("answers.jsonl", "reads.csv", "sensitivity.csv"):
        raw = (EARLY / cohort / name).read_text(encoding="utf-8").encode("utf-8")
        if hashlib.sha256(raw).hexdigest() != source["sha256"][name]:
            raise ValueError(f"{cohort}: unexpected #705 archive for {name}")


def check_answers(cohort, column):
    early = rows(EARLY / cohort / "answers.jsonl")
    late = rows(LATE / cohort / "attempts.jsonl")
    index = rows(ROOT / "answer-index.csv")
    for study, answers, key, count in (("705", early, "case", 64), ("725", late, "id", 20)):
        entries = [r for r in index if r["研究"] == study]
        ids = [r[key] for r in answers]
        ordered = sorted((int(r[column]), r["公開代號"]) for r in entries)
        if len(index) != 84 or len(set(ids)) != count or ordered != list(enumerate(ids, 1)):
            raise ValueError(f"{cohort}: inconsistent answer index for {study}")


def check_summary(cohort, model):
    folder = EARLY / cohort
    observed = rows(folder / "observations.csv")
    summaries = rows(folder / "summary.csv")
    if any(r["模型"] != model for r in observed + summaries):
        raise ValueError(f"{cohort}: unexpected #705 model")
    cases = {r["case"] for r in rows(EARLY / "inputs/conditions.jsonl")}
    ids = {r["匿名代號"] for r in observed}
    if (len(observed) != 64 or len(ids) != 64 or ids != cases
            or ids != {r["case"] for r in rows(folder / "answers.jsonl")}):
        raise ValueError(f"{cohort}: unmatched observations")
    for file, key in (("reads.csv", "匿名代號"), ("sensitivity.csv", "case")):
        if any(r[key] not in cases for r in rows(folder / file)):
            raise ValueError(f"{cohort}: unknown answer in {file}")

    groups = {(r["任務"], r["條件"]) for r in summaries}
    if len(summaries) != 34 or len(groups) != 34:
        raise ValueError(f"{cohort}: incomplete or duplicate summary")
    for row in summaries:
        task, variant = row["任務"], row["條件"]
        aggregate = task in {"十項合計", "兩項合計"}
        group = [r for r in observed if r["條件"] == variant and (aggregate or r["任務"] == task)]
        if not group or len(group) != int(row["對話數"]):
            raise ValueError(f"{cohort}: unexpected sample size for {task} {variant}")
        for label, field in COUNTS.items():
            value = sum(int(r[field] or 0) for r in group)
            if value != int(row[label] or 0):
                raise ValueError(f"{cohort}: {task} {variant} {label} = {value}, expected {row[label]}")
    print(f"{cohort}: 84 answers located, {len(summaries)} summaries x {len(COUNTS)} counts verified")


if __name__ == "__main__":
    sources = json.loads((EARLY / "cohorts.json").read_text("utf-8"))
    for name, column in (("sol", "Sol行號"), ("astra", "Astra行號")):
        check_cohort(name, sources[name])
        check_answers(name, column)
        check_summary(name, sources[name]["model"])
