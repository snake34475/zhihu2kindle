import os
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email import encoders
from datetime import date

# 配置文件路径
CONFIG_FILE = "config.json"


def load_config():
    """加载配置文件"""
    if not os.path.exists(CONFIG_FILE):
        raise FileNotFoundError(f"配置文件 {CONFIG_FILE} 不存在，请先创建配置文件")

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    # 验证必要字段
    required = [
        "sender_email",
        "smtp_server",
        "smtp_port",
        "sender_password",
        "kindle_email",
    ]
    for field in required:
        if field not in config:
            raise ValueError(f"配置文件缺少必要字段: {field}")

    return config


def send_epub_to_kindle(epub_path):
    """发送EPUB文件到Kindle邮箱"""
    if not os.path.exists(epub_path):
        raise FileNotFoundError(f"EPUB文件不存在: {epub_path}")

    config = load_config()

    # 创建邮件
    msg = MIMEMultipart()
    msg["From"] = config["sender_email"]
    msg["To"] = config["kindle_email"]
    msg["Subject"] = f"知乎热榜 {date.today().strftime('%Y-%m-%d')}"

    # 添加文本正文
    text = f"知乎热榜 {date.today().strftime('%Y-%m-%d')}，EPUB 附件请查收。"
    msg.attach(MIMEText(text, "plain", "utf-8"))

    # 添加附件
    with open(epub_path, "rb") as f:
        epub_data = f.read()
    # 使用英文文件名，避免编码问题
    safe_filename = f"zhihu_hot_{date.today().strftime('%Y%m%d')}.epub"
    part = MIMEApplication(epub_data, _subtype="epub+zip")
    part.add_header("Content-Disposition", f'attachment; filename="{safe_filename}"')
    part.add_header("Content-Type", f'application/epub+zip; name="{safe_filename}"')
    msg.attach(part)

    # 发送邮件
    try:
        if config.get("use_ssl", False):
            server = smtplib.SMTP_SSL(config["smtp_server"], config["smtp_port"])
        else:
            server = smtplib.SMTP(config["smtp_server"], config["smtp_port"])
            server.starttls()

        server.login(config["sender_email"], config["sender_password"])
        server.send_message(msg)
        server.quit()
        print(f"邮件发送成功: {epub_path} -> {config['kindle_email']}")
        return True
    except Exception as e:
        print(f"邮件发送失败: {e}")
        return False


if __name__ == "__main__":
    # 测试配置
    try:
        config = load_config()
        print("配置加载成功")
        print(f"发件人: {config['sender_email']}")
        print(f"收件人: {config['kindle_email']}")
    except Exception as e:
        print(f"错误: {e}")
