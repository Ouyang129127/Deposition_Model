"""Build a local display cache from separate V19 output folders."""
import json, math
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parent
dist = root / "dist"
runs = root.parent / "后端计算模块" / "V19_unified" / "runs"

def read(path):
    return json.loads(path.read_text("utf-8-sig"))

def collect(folder, ids):
    job = read(folder / "job.json")
    config = read(folder / "config.json")
    years = sorted(config["years"])
    kind = {"scenario":"情景预测","user_supplied":"用户输入"}.get(config.get("input_kind"),"输入类型未知")
    if folder.name == "2026_scenario" and kind == "情景预测":
        kind = "2026 代理情景（沿用 2025 输入）"
    item = dict(name=folder.name, kind=kind, dates=[], values={key:[] for key in ids},
                updated=datetime.fromtimestamp((folder/"job.json").stat().st_mtime).strftime("%Y-%m-%d %H:%M"))
    for year in years:
        base = folder / str(int(year))
        path = base / f"monthly_rankings_{year}.json"
        if not path.exists():
            break
        frames = read(path)["frames"]
        if len(frames)!=12:
            raise ValueError
        for month, frame in enumerate(frames,1):
            if datetime.fromisoformat(frame["time"]) != datetime(year+month//12, month%12+1, 1):
                raise ValueError
            rows = frame["ranked_pipes"]
            if len(rows)!=len(ids) or {r["pipe_id"] for r in rows}!=ids:
                raise ValueError
            for row in rows:
                h = row["sediment_thickness_mm"]
                if type(h) not in (int,float) or not math.isfinite(h) or h<0:
                    raise ValueError
                item["values"][row["pipe_id"]].append(h/1000)
            item["dates"].append(f"{year}-{month:02}")
    item["complete"] = bool(years) and len(item["dates"])==12*len(years)
    item["status"] = "淤积模拟完成" if item["complete"] else "部分年度可用"
    if not item["dates"]:
        item.update(status="暂无可用月度结果",values={})
    return item

if __name__=="__main__":
    ids=set(read(dist/"v19-history.json")["geometry"])
    items=[]
    for folder in sorted(runs.glob("*/job.json")):
        try:
            items.append(collect(folder.parent,ids))
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            items.append(dict(name=folder.parent.name,dates=[],status="结果不完整或格式异常"))
    tmp=dist/"runs.json.tmp"
    tmp.write_text(json.dumps(items,ensure_ascii=False,separators=(",",":")),"utf8")
    tmp.replace(dist/"runs.json")
