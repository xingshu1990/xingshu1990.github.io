# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 6（主程序）：12 户通知单，一次生成 + 一次排队发信
--------------------------------------------------
整条流水线：
  Excel 台账  →  逐户填模板  →  每户一份 Word  →  每户一封带附件邮件  →  发送 + 日志

安全设计（第 12/13 课的老规矩，一条不少）：
  · 默认干跑：只生成 Word、只组装邮件、只打印计划表，一封都不发
  · --send  才真发；--limit N 只发前 N 户（先小批量试水）
  · 每封之间 sleep，避免触发"每分钟发信超限"
  · 全程写 notice_log.json，谁成功谁失败一目了然
  · 单户失败不影响其他户（try/except 包住每一户）
"""
import os
import sys
import json
import time
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.header import Header
from email.utils import formataddr, formatdate, make_msgid

from docx import Document
from openpyxl import load_workbook

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
TPL = os.path.join(WORK, "通知单模板.docx")
XLSX = os.path.join(WORK, "业主名单.xlsx")
OUTDIR = os.path.join(WORK, "输出")
LOG = os.path.join(WORK, "notice_log.json")

SMTP_HOST, SMTP_PORT = "smtp.139.com", 465
USER = "13587678633@139.com"
PWD = "40256d457906218a5600"

# 物业方固定信息（一改全改，不散落在代码各处）
COMPANY = {
    "物业名称": "阳光花园物业服务中心",
    "发函日期": "2026 年 12 月 9 日",
    "截止日": "2026 年 12 月 31 日",
    "客服电话": "0571-8888 6666",
    "公摊": 120.00,
}
SLEEP_BETWEEN = 3        # 每封间隔秒数


def pad(text, width, align="left"):
    """
    中文对齐专用：一个汉字在屏幕上占 2 格，一个字母占 1 格。
    直接 f"{'姓名':<7}" 会因为"算 1 格"而错位，所以自己数宽度。
    """
    text = str(text)
    w = sum(2 if ord(ch) > 127 else 1 for ch in text)   # 累计"屏幕宽度"
    space = " " * max(0, width - w)
    return space + text if align == "right" else text + space


# ============================================================
# 一、读台账
# ============================================================
def load_roster(path):
    wb = load_workbook(path, read_only=True)
    ws = wb.active
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None:
            continue
        rows.append({
            "房号": r[0], "姓名": r[1], "电话": r[2], "邮箱": r[3],
            "面积": r[4], "单价": r[5], "欠费月数": r[6], "金额": r[7],
        })
    wb.close()
    return rows


# ============================================================
# 二、替换占位符（做法 C，第 15 课零件 4 的成果直接搬来用）
# ============================================================
def replace_in_paragraph(p, mapping):
    if not p.runs:
        return 0
    full = "".join(r.text for r in p.runs)
    if "{{" not in full:
        return 0
    new = full
    for k, v in mapping.items():
        new = new.replace("{{" + k + "}}", str(v))
    p.runs[0].text = new
    for r in p.runs[1:]:
        r.text = ""
    return 1


def fill_doc(tpl, out, mapping):
    doc = Document(tpl)
    for p in doc.paragraphs:
        replace_in_paragraph(p, mapping)
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_paragraph(p, mapping)
    doc.save(out)
    return out


# ============================================================
# 三、给一户算好"要填什么"
# ============================================================
def build_mapping(person, seq):
    return {
        "编号": f"WY-2026-{seq:04d}",
        "姓名": person["姓名"],
        "房号": person["房号"],
        "面积": f'{person["面积"]:.1f}',
        "单价": f'{person["单价"]:.2f}',
        "欠费月数": person["欠费月数"],
        "金额": f'{person["金额"]:.2f}',
        "合计": f'{person["金额"] + COMPANY["公摊"]:.2f}',
        "公摊": f'{COMPANY["公摊"]:.2f}',
        **{k: COMPANY[k] for k in ("物业名称", "发函日期", "截止日", "客服电话")},
    }


# ============================================================
# 四、组装一封邮件（不发送，只交回对象和体积）
# ============================================================
def build_mail(person, docx_path):
    m = build_mapping(person, 0)  # 仅用于取金额
    subject = f"物业费缴纳通知单 - {person['房号']} {person['姓名']}"

    html = f"""
    <div style="font-family:微软雅黑,Arial;font-size:14px;line-height:1.9;color:#222">
      <p>{person['姓名']} 业主您好：</p>
      <p>您名下 <b>{person['房号']}</b> 室，累计欠缴物业费
         <b>{person['欠费月数']}</b> 个月，应缴金额
         <b style="color:#c00000">{person['金额']:.2f} 元</b>。</p>
      <p>请于 {COMPANY['截止日']} 前完成缴纳。通知单原件见附件。</p>
      <p style="color:#888;font-size:12px">{COMPANY['物业名称']}　{COMPANY['客服电话']}</p>
    </div>
    """

    msg = MIMEMultipart("mixed")
    msg["From"] = formataddr((str(Header(COMPANY["物业名称"], "utf-8")), USER))
    msg["To"] = person["邮箱"]
    msg["Subject"] = Header(subject, "utf-8")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="139.com")

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(
        f"{person['姓名']}业主您好，您应缴物业费 {person['金额']:.2f} 元，详见附件。",
        "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))
    msg.attach(alt)

    with open(docx_path, "rb") as f:
        raw = f.read()
    part = MIMEApplication(raw)
    part.add_header("Content-Disposition", "attachment",
                    filename=("utf-8", "", os.path.basename(docx_path)))
    msg.attach(part)

    text = msg.as_string()
    return msg, text, len(raw), len(text.encode("utf-8"))


# ============================================================
# 五、主流程
# ============================================================
def main():
    do_send = "--send" in sys.argv
    limit = 999
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    os.makedirs(OUTDIR, exist_ok=True)

    # 5.1 前置检查：模板和台账在不在
    for path in (TPL, XLSX):
        if not os.path.exists(path):
            print(f"❌ 缺少文件：{path}")
            print("   先跑 day15_make_roster.py 和 day15_make_template.py")
            return

    people = load_roster(XLSX)
    print(f"台账读入 {len(people)} 户，模板 {os.path.getsize(TPL)} 字节")
    print("=" * 74)

    # 5.2 逐户生成 Word + 组装邮件
    jobs = []
    t0 = time.time()
    for i, person in enumerate(people, start=1):
        mapping = build_mapping(person, i)
        out = os.path.join(OUTDIR, f"通知单_{person['房号']}_{person['姓名']}.docx")
        fill_doc(TPL, out, mapping)
        msg, text, raw_size, mail_size = build_mail(person, out)
        jobs.append({"seq": i, "person": person, "docx": out,
                     "mail": text, "raw": raw_size, "size": mail_size})
    cost = time.time() - t0

    # 5.3 打印计划表（干跑时这就是"预览"）
    print(pad("序号", 6) + pad("房号", 10) + pad("姓名", 8) +
          pad("邮箱", 28) + pad("附件", 10, "right") + pad("整封", 10, "right"))
    print("-" * 74)
    for j in jobs:
        p = j["person"]
        print(pad(j["seq"], 6) + pad(p["房号"], 10) + pad(p["姓名"], 8) +
              pad(p["邮箱"], 28) +
              pad(f'{j["raw"] / 1024:.1f}K', 10, "right") +
              pad(f'{j["size"] / 1024:.1f}K', 10, "right"))
    print("-" * 74)
    total_mail = sum(j["size"] for j in jobs)
    print(f"共 {len(jobs)} 封，合计 {total_mail / 1024:.1f} KB，"
          f"平均每封 {total_mail / len(jobs) / 1024:.1f} KB")
    print(f"生成 Word + 组装邮件耗时 {cost:.2f} 秒，平均每户 {cost / len(jobs) * 1000:.0f} 毫秒")

    # 5.4 干跑到此为止
    if not do_send:
        print("=" * 74)
        print("【干跑】12 份 Word 已生成到 通知单/输出/，12 封邮件已组装但未发送。")
        print("        确认无误后加 --send 真发；想先试水用 --send --limit 2")
        write_log(jobs, sent=[], mode="dry-run")
        return

    # 5.5 真发（每户独立 try，一封失败不影响后面的）
    print("=" * 74)
    print(f"开始发送（每封间隔 {SLEEP_BETWEEN} 秒）...")
    sent, failed = [], []
    server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=60,
                              context=ssl.create_default_context())
    server.login(USER, PWD)

    for idx, j in enumerate(jobs[:limit], start=1):
        p = j["person"]
        try:
            refused = server.sendmail(USER, [p["邮箱"]], j["mail"])
            if refused:
                failed.append({"姓名": p["姓名"], "邮箱": p["邮箱"],
                               "原因": f"被拒收：{refused}"})
                print(f"  [{idx}/{limit}] {p['姓名']} ❌ 被拒收 {refused}")
            else:
                sent.append({"姓名": p["姓名"], "邮箱": p["邮箱"], "KB": round(j["size"] / 1024, 1)})
                print(f"  [{idx}/{limit}] {p['姓名']} ✅ 已送达 {j['size'] / 1024:.1f} KB")
        except Exception as e:                       # 单户出错，记下来继续下一户
            failed.append({"姓名": p["姓名"], "邮箱": p["邮箱"], "原因": f"{type(e).__name__}: {e}"})
            print(f"  [{idx}/{limit}] {p['姓名']} ❌ {type(e).__name__}: {e}")
        if idx < limit:
            time.sleep(SLEEP_BETWEEN)

    server.quit()

    print("-" * 74)
    print(f"发送结束：成功 {len(sent)} 封，失败 {len(failed)} 封")
    for f in failed:
        print(f"  失败：{f['姓名']}（{f['邮箱']}）→ {f['原因']}")
    write_log(jobs, sent, mode="send", failed=failed)


def write_log(jobs, sent, mode, failed=None):
    data = {
        "时间": time.strftime("%Y-%m-%d %H:%M:%S"),
        "模式": mode,
        "户数": len(jobs),
        "成功": len(sent),
        "失败": failed or [],
        "明细": [{"房号": j["person"]["房号"], "姓名": j["person"]["姓名"],
                  "邮箱": j["person"]["邮箱"], "附件字节": j["raw"],
                  "邮件字节": j["size"],
                  "文件": os.path.basename(j["docx"])} for j in jobs],
    }
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"日志已写入：{LOG}")


if __name__ == "__main__":
    main()
