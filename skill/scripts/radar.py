#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hackathon-radar 状态机 · 去重 + 分类 + 归档

职责（确定性的部分交给脚本，读页/写文案交给 Claude）：
  1. 对本次扫到的候选黑客松去重（对照 state/seen.json）
  2. 分类：new（新发现）/ updated（截止时间变了）/ known（已推过）/ expired（已截止）
  3. 计算紧急度（报名截止 N 天内）
  4. 写回状态，剪除过期太久的记录

用法：
  # 分类并写回状态（Claude 把扫到的候选写成 candidates.json 再调用）
  python radar.py classify --candidates cand.json --today 2026-07-14

  # 只看不写（预演）
  python radar.py classify --candidates cand.json --today 2026-07-14 --dry-run

  # 看状态统计
  python radar.py stats

candidates.json 格式（数组）：
  [
    {
      "source": "datafountain",          # 源 id（见 sources.yaml）
      "title": "xxx 大模型应用大赛",       # 必填
      "url": "https://...",              # 报名/详情页链接，去重主键
      "deadline": "2026-08-01",          # 报名截止 YYYY-MM-DD，未知留 null
      "organizer": "华为云",              # 主办方，可空
      "prize": "50万奖金池",              # 奖金，可空
      "tracks": "AI Agent / 多模态",      # 赛题方向，可空
      "register": "官网报名：https://..." # ⭐报名方式（链接/小程序/群），可空
    }
  ]

输出（stdout，JSON）：分好组的 digest 素材 { urgent, new, updated, ongoing, expired, summary }
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import date, datetime

# Windows 下 stdout 默认走控制台编码(GBK)，重定向到文件会把中文写坏。
# 强制 UTF-8 输出，保证 `python radar.py ... > out.json` 落盘正确。
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_STATE = os.path.join(os.path.dirname(ROOT), "state", "seen.json")
# 当 skill 被复制进 .claude/skills 时 state 目录可能不同，允许 --state 覆盖


def norm_key(item):
    """去重主键：优先 url，其次 source+title 归一化。"""
    url = (item.get("url") or "").strip().rstrip("/")
    if url:
        base = url.split("?")[0].split("#")[0]
        return hashlib.md5(base.encode("utf-8")).hexdigest()[:16]
    src = (item.get("source") or "").strip()
    title = "".join((item.get("title") or "").split())  # 去所有空白
    return hashlib.md5((src + "|" + title).encode("utf-8")).hexdigest()[:16]


def parse_date(s):
    if not s:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y年%m月%d日"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def load_state(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"version": 1, "events": {}}


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def days_left(deadline, today):
    d = parse_date(deadline)
    if not d:
        return None
    return (d - today).days


def classify(args):
    today = parse_date(args.today) or date.today()
    urgent_days = args.urgent_days
    with open(args.candidates, "r", encoding="utf-8") as f:
        candidates = json.load(f)
    state = load_state(args.state)
    events = state.setdefault("events", {})

    groups = {"urgent": [], "new": [], "updated": [], "ongoing": [], "expired": []}
    today_str = today.isoformat()

    for item in candidates:
        key = norm_key(item)
        dl = item.get("deadline")
        dleft = days_left(dl, today)
        rec = events.get(key)

        # 分类状态
        if rec is None:
            status = "new"
            events[key] = {
                "source": item.get("source"),
                "title": item.get("title"),
                "url": item.get("url"),
                "deadline": dl,
                "first_seen": today_str,
                "last_seen": today_str,
                "last_pushed": None,
                "deadline_history": [dl] if dl else [],
            }
        else:
            rec["last_seen"] = today_str
            old_dl = rec.get("deadline")
            if dl and dl != old_dl:
                status = "updated"
                rec["deadline"] = dl
                rec.setdefault("deadline_history", [])
                if dl not in rec["deadline_history"]:
                    rec["deadline_history"].append(dl)
            else:
                status = "known"

        enriched = dict(item)
        enriched["_key"] = key
        enriched["_status"] = status
        enriched["_days_left"] = dleft

        # 分组（优先级：过期 > 紧急 > 新增/更新 > 持续开放）
        if dleft is not None and dleft < 0:
            groups["expired"].append(enriched)
        elif dleft is not None and dleft <= urgent_days:
            groups["urgent"].append(enriched)
        elif status == "new":
            groups["new"].append(enriched)
        elif status == "updated":
            groups["updated"].append(enriched)
        else:
            groups["ongoing"].append(enriched)

    # 排序：紧急按剩余天数升序；其它按截止升序（无截止排最后）
    def sort_key(e):
        d = e.get("_days_left")
        return (d is None, d if d is not None else 10**9)

    for g in groups:
        groups[g].sort(key=sort_key)

    # 剪除过期 > 30 天的记录，避免 state 无限膨胀
    pruned = 0
    for key in list(events.keys()):
        dl = events[key].get("deadline")
        dleft = days_left(dl, today)
        if dleft is not None and dleft < -30:
            del events[key]
            pruned += 1

    summary = {
        "today": today_str,
        "candidates": len(candidates),
        "urgent": len(groups["urgent"]),
        "new": len(groups["new"]),
        "updated": len(groups["updated"]),
        "ongoing": len(groups["ongoing"]),
        "expired": len(groups["expired"]),
        "pruned": pruned,
        "digest_worthy": len(groups["urgent"]) + len(groups["new"]) + len(groups["updated"]),
    }

    if not args.dry_run:
        # 标记本次推送的（urgent+new+updated）last_pushed
        for g in ("urgent", "new", "updated"):
            for e in groups[g]:
                if e["_key"] in events:
                    events[e["_key"]]["last_pushed"] = today_str
        save_state(args.state, state)

    print(json.dumps({"summary": summary, "groups": groups}, ensure_ascii=False, indent=2))


def stats(args):
    state = load_state(args.state)
    events = state.get("events", {})
    today = date.today()
    active = sum(1 for e in events.values()
                 if (days_left(e.get("deadline"), today) or 1) >= 0)
    print(json.dumps({
        "total_tracked": len(events),
        "active": active,
        "state_file": args.state,
    }, ensure_ascii=False, indent=2))


def main():
    # --state 作为公共参数，放到父解析器，子命令前后都能用
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--state", default=DEFAULT_STATE, help="状态文件路径")

    p = argparse.ArgumentParser(description="hackathon-radar 状态机", parents=[parent])
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("classify", help="去重分类并写回状态", parents=[parent])
    c.add_argument("--candidates", required=True)
    c.add_argument("--today", default=None, help="YYYY-MM-DD，不填用系统日期")
    c.add_argument("--urgent-days", type=int, default=7)
    c.add_argument("--dry-run", action="store_true")
    c.set_defaults(func=classify)

    s = sub.add_parser("stats", help="状态统计", parents=[parent])
    s.set_defaults(func=stats)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
