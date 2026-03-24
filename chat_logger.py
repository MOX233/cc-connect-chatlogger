#!/usr/bin/env python3
"""
飞书 x Claude Code 对话记录器
- 实时监控 cc-connect 日志，提取对话内容保存到每日文件
- 每天深夜 12 点自动总结当天对话
"""

import os
import re
import json
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# ============ 配置 ============
# 对话记录保存目录
CHAT_LOG_DIR = os.path.expanduser("~/cc-connect-chatlogs")
# cc-connect 日志文件路径
CC_LOG_FILE = os.path.expanduser("~/.cc-connect/logs/cc-connect.log")
# ==============================

os.makedirs(CHAT_LOG_DIR, exist_ok=True)


def get_today_file():
    """获取今天的对话记录文件路径"""
    today = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(CHAT_LOG_DIR, f"{today}.md")


def append_to_daily_log(content):
    """追加内容到今天的日志文件"""
    filepath = get_today_file()
    is_new = not os.path.exists(filepath)
    with open(filepath, "a", encoding="utf-8") as f:
        if is_new:
            today = datetime.now().strftime("%Y-%m-%d")
            f.write(f"# 飞书 x Claude Code 对话记录 - {today}\n\n")
        f.write(content)


def parse_log_line(line):
    """解析 cc-connect 日志行，提取有用信息"""
    # 提取时间戳
    time_match = re.match(r'time=(\S+)', line)
    timestamp = time_match.group(1) if time_match else ""

    # 提取消息内容
    msg_match = re.search(r'msg="([^"]*)"', line)
    msg = msg_match.group(1) if msg_match else ""

    # 提取平台
    platform_match = re.search(r'platform=(\S+)', line)
    platform = platform_match.group(1) if platform_match else ""

    # 提取用户
    user_match = re.search(r'user=(\S+)', line)
    user = user_match.group(1) if user_match else ""

    # 提取会话
    session_match = re.search(r'session=(\S+)', line)
    session = session_match.group(1) if session_match else ""

    # 提取用户消息内容
    content_match = re.search(r'content="([^"]*)"', line)
    content = content_match.group(1) if content_match else ""

    # 提取 agent 响应
    response_match = re.search(r'response="([^"]*)"', line)
    response = response_match.group(1) if response_match else ""

    return {
        "timestamp": timestamp,
        "msg": msg,
        "platform": platform,
        "user": user,
        "session": session,
        "content": content,
        "response": response,
        "raw": line.strip()
    }


def format_timestamp(ts):
    """格式化时间戳为可读格式"""
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.strftime("%H:%M:%S")
    except (ValueError, AttributeError):
        return datetime.now().strftime("%H:%M:%S")


def monitor_log():
    """实时监控 cc-connect 日志文件"""
    print(f"[Chat Logger] 开始监控日志: {CC_LOG_FILE}")
    print(f"[Chat Logger] 对话记录保存目录: {CHAT_LOG_DIR}")

    # 等待日志文件存在
    while not os.path.exists(CC_LOG_FILE):
        print(f"[Chat Logger] 等待日志文件创建: {CC_LOG_FILE}")
        time.sleep(5)

    # 从文件末尾开始监控（不读历史）
    with open(CC_LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
        # 跳到文件末尾
        f.seek(0, 2)

        while True:
            line = f.readline()
            if not line:
                time.sleep(0.5)
                continue

            line = line.strip()
            if not line:
                continue

            parsed = parse_log_line(line)

            # 记录用户发送的消息
            if "processing message" in parsed["msg"]:
                ts = format_timestamp(parsed["timestamp"])
                entry = f"**[{ts}] 用户 ({parsed['user']}):**\n"
                if parsed["content"]:
                    entry += f"{parsed['content']}\n\n"
                else:
                    entry += f"_(消息已接收)_\n\n"
                append_to_daily_log(entry)
                print(f"[Chat Logger] 记录用户消息 @ {ts}")

            # 记录 Claude 的响应
            elif "response" in parsed["msg"].lower() or parsed["response"]:
                ts = format_timestamp(parsed["timestamp"])
                response_text = parsed["response"] or parsed["msg"]
                entry = f"**[{ts}] Claude Code:**\n{response_text}\n\n---\n\n"
                append_to_daily_log(entry)
                print(f"[Chat Logger] 记录 Claude 响应 @ {ts}")

            # 记录会话启动
            elif "session started" in parsed["msg"]:
                ts = format_timestamp(parsed["timestamp"])
                entry = f"---\n\n### 新会话 @ {ts}\n\n"
                append_to_daily_log(entry)

            # 记录 agent 输出（捕获更多对话内容）
            elif any(keyword in parsed["msg"] for keyword in
                     ["agent output", "message sent", "reply", "sending message"]):
                ts = format_timestamp(parsed["timestamp"])
                entry = f"**[{ts}] Claude Code 回复:**\n{parsed['msg']}\n\n"
                append_to_daily_log(entry)


if __name__ == "__main__":
    try:
        monitor_log()
    except KeyboardInterrupt:
        print("\n[Chat Logger] 已停止监控")
    except Exception as e:
        print(f"[Chat Logger] 错误: {e}")
        raise
