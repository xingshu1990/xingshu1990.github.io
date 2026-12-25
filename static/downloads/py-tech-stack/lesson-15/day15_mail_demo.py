# -*- coding: utf-8 -*-
"""
第 15 课 · 零件 5：用 Python 发一封带附件的邮件
--------------------------------------------------
本脚本默认「干跑」：只把邮件组装出来、打印体积，不真发。
  想看组装出来的邮件源码：  python day15_mail_demo.py
  只测账号能不能登录：      python day15_mail_demo.py --login
  真的发出去：              python day15_mail_demo.py --send
⚠ 上课时请不要加 --send，避免给学员邮箱灌测试信。
"""
import os
import sys
import ssl
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.header import Header
from email.utils import formataddr, formatdate, make_msgid

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "通知单")
OUTDIR = os.path.join(WORK, "输出")

# ---------- 账号信息（真实项目里绝不能写死在代码里） ----------
SMTP_HOST = "smtp.139.com"
SMTP_PORT = 465            # 465 = SSL 加密端口；587 是 STARTTLS
USER = "13587678633@139.com"
# 139 邮箱要用「授权码」不是登录密码：设置 → 账户 → 开启 SMTP → 生成授权码
PWD = "40256d457906218a5600"
TO = "13587678633@139.com"

SUBJECT = "【测试】物业费缴纳通知单 - 1-101 张伟"
BODY_HTML = """
<div style="font-family:微软雅黑,Arial;font-size:14px;line-height:1.8">
  <p>张伟 业主您好：</p>
  <p>您名下 <b>1-101</b> 室应缴物业费 <b style="color:#c00000">801.00</b> 元，
     请于 2026 年 12 月 31 日前缴纳。</p>
  <p>通知单原件见附件。</p>
</div>
"""

# ============================================================
# 1. 组装邮件：三层结构
# ============================================================
# 第一层 mixed：能装"正文 + 附件"的混合信封
msg = MIMEMultipart("mixed")
msg["From"] = formataddr((str(Header("阳光花园物业", "utf-8")), USER))
msg["To"] = TO
msg["Subject"] = Header(SUBJECT, "utf-8")      # 中文主题必须过 Header 编码，否则乱码
msg["Date"] = formatdate(localtime=True)
msgid = make_msgid(domain="139.com")           # 给这封信一个全球唯一编号
msg["Message-ID"] = msgid

# 第二层 alternative：同一封正文的两种版本（纯文本兜底 + HTML 好看版）
alt = MIMEMultipart("alternative")
alt.attach(MIMEText("张伟业主您好，您应缴物业费 801.00 元，详见附件。", "plain", "utf-8"))
alt.attach(MIMEText(BODY_HTML, "html", "utf-8"))
msg.attach(alt)                                 # 把第二层塞进第一层

# ============================================================
# 2. 挂附件（Word 通知单）
# ============================================================
docx_name = "通知单_1-101_张伟.docx"
docx_path = os.path.join(OUTDIR, docx_name)

if os.path.exists(docx_path):
    with open(docx_path, "rb") as f:            # 附件必须用 "rb" 二进制读
        raw = f.read()
    part = MIMEApplication(raw)                 # 二进制内容用 MIMEApplication
    part.add_header("Content-Disposition", "attachment",
                    filename=("utf-8", "", docx_name))   # 中文文件名要标 utf-8
    msg.attach(part)
    print(f"已挂附件：{docx_name}")
else:
    raw = b""
    print(f"⚠ 没找到 {docx_path}，先跑 day15_fill_docx.py")

# ============================================================
# 3. 体积账（数学小灶）
# ============================================================
raw_text = msg.as_string()
raw_bytes = len(raw_text.encode("utf-8"))
print("-" * 56)
print(f"附件原始大小：{len(raw):>7} 字节")
print(f"编码后整封邮件：{raw_bytes:>7} 字节")
print(f"膨胀倍数：{raw_bytes / max(len(raw), 1):.2f} 倍")
print(f"换算成 KB：{raw_bytes / 1024:.1f} KB")

# ============================================================
# 4. 干跑：打印邮件源码的头部，让你看见邮件长什么样
# ============================================================
if "--send" not in sys.argv and "--login" not in sys.argv:
    print("-" * 56)
    print("【干跑模式】以下是邮件源码前 22 行：")
    for line in raw_text.splitlines()[:22]:
        print("  " + line[:100])
    print("-" * 56)
    print("邮件已组装完成，未发送。")
    print("加 --login 只测登录；加 --send 才真的发。")
    sys.exit(0)

# ============================================================
# 5. 连服务器：登录 → （可选）发送 → 退出
# ============================================================
print("-" * 56)
print(f"连接 {SMTP_HOST}:{SMTP_PORT} ...")
server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=60,
                          context=ssl.create_default_context())
server.login(USER, PWD)                 # 账号或授权码错 → SMTPAuthenticationError
print("登录成功")

if "--login" in sys.argv:
    code, resp = server.noop()          # NOOP = 敲一下门，看对方还在不在
    print(f"NOOP 返回：{code} {resp.decode(errors='ignore')}")
    server.quit()
    print("已断开。本次只验证了账号可用，没有发信。")
    sys.exit(0)

refused = server.sendmail(USER, [TO], raw_text)   # 返回"被拒绝的收件人"字典
server.quit()
print(f"发送完成，被拒绝的收件人：{refused}")
print(f"messageId: {msgid}")
