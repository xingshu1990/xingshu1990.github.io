# -*- coding: utf-8 -*-
"""
assistant34/assistant.py —— 第 34 课重构：原 day32_assistant.py 搬进包（总调度）

    handle(mid, text)
        │
        ├─ ① 路由  day32_router.route(text)           前台导诊
        │
        ├─ task     → day32_task.run_task_text(...)   办事专线（第 31 课 Agent）
        ├─ feedback → FeedbackAnalyzer.analyze(...)   反馈专线（第 16/17/18/20 课）
        ├─ clarify  → 反问话术（缺什么问什么）
        └─ chat     → 兜底话术（告诉用户能干什么）

    batch()  19 条混合消息跑一遍 → 对照标准答案算四个指标 → 写文件
        code/助手报告.md     给人看
        code/助手记录.json   给程序看（下一课/别的系统可以直接读）

运行：
    python day32_assistant.py                批量跑 19 条，写报告
    python day32_assistant.py --ask "番茄还有货吗？"   单条问答
"""
import json
import os
import sys
import time

from . import data as D
from . import router as R
from . import task as TK
from .feedback import FeedbackAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))   # 指向 assistant34/ 包目录
OUT_DIR = os.getcwd()                                # 第 36 课：产物写到「运行命令时所在目录」，不再假设包旁边就是 code/

FEEDBACK_REPLY = ("已登记为【%s】（好评 %.3f / 差评 %.3f）；"
                  "关键词：%s；最像：%s；归入 堆%s %s")
CLARIFY_REPLY = ("想帮您办，但还缺信息：%s。请补充商品名（番茄/土豆/苹果/鸡蛋）、"
                 "地址（小区/公司/乡下）或订单号（A1024…）。")
CHAT_REPLY = ("您好！我可以帮您：① 查价格/库存/运费/订单"
              "（例：土豆送到乡下多少钱？还有货吗？）② 登记留言反馈（直接说您想说的话）。")
EMPTY_REPLY = "（空消息）请说一句话，我才能知道您要办什么。"

_FB = None          # 反馈专线只初始化一次（训练 NB + 聚类要一点时间）


def get_feedback():
    global _FB
    if _FB is None:
        _FB = FeedbackAnalyzer()
    return _FB


def handle(mid, text):
    """核心入口：一句话 → 一条统一格式的记录"""
    r = R.route(text)
    rec = {"id": mid, "input": text, "route": r["route"], "intent": r["intent"],
           "why": r["why"], "reply": "", "detail": {}}

    if not (text or "").strip():
        rec["reply"] = EMPTY_REPLY
        return rec

    if r["route"] == "task":
        out = TK.run_task_text(mid, r)
        rec["reply"] = out["reply"]
        rec["detail"] = {"task": out["task"],
                         "n_steps": out["res"]["n_steps"],
                         "stop_by": out["res"]["stop_by"],
                         "tools": [t["tool"] for t in out["res"]["trace"] if t["kind"] == "call"],
                         "answer": out["res"]["answer"]}
    elif r["route"] == "feedback":
        fb = get_feedback().analyze(text)
        sim_txt = " ".join("%s(%.3f)" % (s["num"], s["sim"]) for s in fb["similar"])
        kw_txt = " / ".join("%s %.3f" % (w, s) for w, s in fb["keywords"]) or "（无）"
        rec["reply"] = FEEDBACK_REPLY % (
            fb["sentiment"], fb["good_score"], fb["bad_score"], kw_txt, sim_txt,
            fb["cluster"] if fb["cluster"] else "-", fb["cluster_name"])
        rec["detail"] = {k: fb[k] for k in (
            "tokens", "sentiment", "good_score", "bad_score", "keywords",
            "similar", "cluster", "cluster_name", "cluster_avg")}
    elif r["route"] == "clarify":
        rec["reply"] = CLARIFY_REPLY % r["why"]
    else:
        rec["reply"] = CHAT_REPLY
    return rec


def evaluate(records, messages):
    """对照 gold 算四个指标（只评测，不参与上面的 handle）"""
    msg_of = {m["id"]: m for m in messages}
    n_route = n_task = n_task_ok = n_fb = n_fb_ok = n_chat = n_chat_ok = 0
    for rec in records:
        m = msg_of[rec["id"]]
        n_route += (rec["route"] == m["gold_route"])
        if m["gold_route"] == "task":
            n_task += 1
            d = rec["detail"]
            if (rec["route"] == "task" and rec["intent"] == m["gold_intent"]
                    and d.get("stop_by") == "finish" and d.get("tools") == m["gold_tools"]):
                n_task_ok += 1
        elif m["gold_route"] == "feedback":
            n_fb += 1
            if rec["route"] == "feedback" and rec["detail"]["sentiment"] == m["gold_label"]:
                n_fb_ok += 1
        elif m["gold_route"] in ("chat", "clarify"):
            n_chat += 1
            n_chat_ok += (rec["route"] == m["gold_route"])
    return {"n": len(records), "route_ok": n_route, "task": n_task, "task_ok": n_task_ok,
            "fb": n_fb, "fb_ok": n_fb_ok, "chat": n_chat, "chat_ok": n_chat_ok}


def batch(write=True):
    messages = D.MESSAGES
    t0 = time.perf_counter()
    records = [handle(m["id"], m["text"]) for m in messages]
    elapsed_ms = (time.perf_counter() - t0) * 1000
    metrics = evaluate(records, messages)
    metrics["elapsed_ms"] = elapsed_ms

    if write:
        json_path = os.path.join(OUT_DIR, "助手记录.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"metrics": metrics, "records": records}, f,
                      ensure_ascii=False, indent=2)
        md_path = os.path.join(OUT_DIR, "助手报告.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(render_report(records, messages, metrics))
    return records, metrics


def render_report(records, messages, metrics):
    L = []
    L.append("# 社区团购小助手 · 运行报告\n")
    L.append("- 消息总数：%d 条（办事 %d / 反馈 %d / 反问澄清 %d / 闲聊 %d）" % (
        metrics["n"], metrics["task"], metrics["fb"],
        sum(1 for m in messages if m["gold_route"] == "clarify"),
        sum(1 for m in messages if m["gold_route"] == "chat")))
    L.append("- 路由正确：%d / %d = %.1f%%" % (
        metrics["route_ok"], metrics["n"], 100.0 * metrics["route_ok"] / metrics["n"]))
    L.append("- 办事端到端通过：%d / %d = %.1f%%（意图对 + 工具链对 + 正常收尾）" % (
        metrics["task_ok"], metrics["task"], 100.0 * metrics["task_ok"] / metrics["task"]))
    L.append("- 反馈情感正确：%d / %d = %.1f%%" % (
        metrics["fb_ok"], metrics["fb"], 100.0 * metrics["fb_ok"] / metrics["fb"]))
    L.append("- 闲聊 / 反问正确：%d / %d" % (metrics["chat_ok"], metrics["chat"]))
    L.append("- 整批 19 条耗时：%.1f ms（%.2f ms/条）\n" % (
        metrics["elapsed_ms"], metrics["elapsed_ms"] / metrics["n"]))
    L.append("## 一、分流总表\n")
    L.append("| 编号 | 去向 | 意图/判定 | 输入 | 输出摘要 |")
    L.append("|---|---|---|---|---|")
    for rec in records:
        tag = rec["intent"] or ""
        if rec["route"] == "feedback":
            tag = rec["detail"]["sentiment"]
        elif rec["route"] == "task":
            tag = "%s（%d 步）" % (rec["intent"], rec["detail"]["n_steps"])
        reply = rec["reply"].replace("|", "／")
        if len(reply) > 46:
            reply = reply[:46] + "…"
        L.append("| %s | %s | %s | %s | %s |" % (
            rec["id"], D.ROUTE_NAMES[rec["route"]], tag, rec["input"], reply))
    L.append("\n## 二、反馈专线的主题堆分布\n")
    fb = get_feedback()
    L.append("| 堆号 | 主题名 | 条数 | 好评 | 差评 | 本批留言 |")
    L.append("|---|---|---|---|---|---|")
    hit = {}
    for rec in records:
        if rec["route"] == "feedback" and rec["detail"]["cluster"]:
            hit.setdefault(rec["detail"]["cluster"], []).append(rec["id"])
    for k in range(1, 7):
        info = fb.cluster_info[k]
        L.append("| 堆%d | %s | %d | %d | %d | %s |" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            "、".join(hit.get(k, [])) or "—"))
    L.append("\n> 读法：堆是按「用词像不像」分的，不是按态度分的。")
    L.append("> 堆1 里 11 条有 2 条好评（017、025），堆2 里 9 条有 7 条好评 —— 想判态度请走情感模型，不要拿堆号当标签。\n")
    L.append("## 三、逐条完整回复\n")
    for rec in records:
        L.append("- **%s**（%s）%s" % (rec["id"], D.ROUTE_NAMES[rec["route"]], rec["input"]))
        L.append("  - 路由依据：%s" % rec["why"])
        L.append("  - 回复：%s" % rec["reply"])
    L.append("\n## 四、产出的文件\n")
    L.append("- `code/助手记录.json`：19 条完整记录（含路由依据、工具链、相似留言、主题堆）")
    L.append("- `code/助手报告.md`：本文件")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--ask":
        rec = handle("ADHOC", sys.argv[2])
        print("你：%s" % sys.argv[2])
        print("去向：%s（%s）" % (D.ROUTE_NAMES[rec["route"]], rec["why"]))
        print("助手：%s" % rec["reply"])
    else:
        recs, met = batch(write=True)
        print("=" * 72)
        print("社区团购小助手 · 批量验收（19 条混合消息）")
        print("=" * 72)
        for rec in recs:
            print("%s %-8s %s" % (rec["id"], rec["route"], rec["input"]))
            print("     → %s" % rec["reply"])
        print()
        print("路由正确      ：%d / %d" % (met["route_ok"], met["n"]))
        print("办事端到端通过：%d / %d" % (met["task_ok"], met["task"]))
        print("反馈情感正确  ：%d / %d" % (met["fb_ok"], met["fb"]))
        print("闲聊/反问正确 ：%d / %d" % (met["chat_ok"], met["chat"]))
        print("整批耗时      ：%.1f ms（%.2f ms/条）" % (
            met["elapsed_ms"], met["elapsed_ms"] / met["n"]))
        print()
        print("已写出：助手报告.md / 助手记录.json")
