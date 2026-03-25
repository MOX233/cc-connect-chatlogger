#!/usr/bin/env python3
"""
飞书 x Claude Code 对话记录器（v2）
- 定期读取 cc-connect 的 session JSON 文件，提取对话内容
- 按日期保存到 Markdown 文件
"""

import os
import json
import glob
import time
from datetime import datetime, timezone

# ============ 配置 ============
# 对话记录保存目录
CHAT_LOG_DIR = os.path.expanduser("~/cc-connect-chatlogs")
# cc-connect session 文件目录
SESSION_DIR = os.path.expanduser("~/.cc-connect/sessions")
# 轮询间隔（秒）
POLL_INTERVAL = 10
# ==============================

os.makedirs(CHAT_LOG_DIR, exist_ok=True)

# 记录已经写入的消息数量（按 session 文件 + session id 追踪）
logged_counts = {}


def get_daily_file(timestamp_str):
    """根据消息时间戳获取对应日期的文件路径"""
    try:
        dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        dt_local = dt.astimezone()
        date_str = dt_local.strftime("%Y-%m-%d")
    except (ValueError, AttributeError):
        date_str = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(CHAT_LOG_DIR, f"{date_str}.md"), date_str


def format_time(timestamp_str):
    """格式化时间戳为本地时间 HH:MM:SS"""
    try:
        dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        dt_local = dt.astimezone()
        return dt_local.strftime("%H:%M:%S")
    except (ValueError, AttributeError):
        return datetime.now().strftime("%H:%M:%S")


def ensure_daily_header(filepath, date_str):
    """确保日志文件有标题头"""
    if not os.path.exists(filepath):
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# 飞书 x Claude Code 对话记录 - {date_str}\n\n")


def append_message(filepath, date_str, role, content, timestamp_str):
    """追加一条消息到日志文件"""
    ensure_daily_header(filepath, date_str)
    time_str = format_time(timestamp_str)

    with open(filepath, "a", encoding="utf-8") as f:
        if role == "user":
            f.write(f"**[{time_str}] 用户:**\n\n")
        else:
            f.write(f"**[{time_str}] Claude Code:**\n\n")

        clean_content = content.strip()
        f.write(f"{clean_content}\n\n---\n\n")


def process_session_file(filepath):
    """处理一个 session JSON 文件，提取新消息"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"[Chat Logger] 读取 session 文件失败: {filepath}, {e}")
        return

    sessions = data.get("sessions", {})

    for session_id, session_data in sessions.items():
        history = session_data.get("history", [])
        track_key = f"{filepath}:{session_id}"

        already_logged = logged_counts.get(track_key, 0)

        if len(history) <= already_logged:
            continue

        new_messages = history[already_logged:]
        for msg in new_messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            timestamp = msg.get("timestamp", "")

            if not content or role not in ("user", "assistant"):
                already_logged += 1
                continue

            daily_file, date_str = get_daily_file(timestamp)
            append_message(daily_file, date_str, role, content, timestamp)

            role_label = "用户" if role == "user" else "Claude"
            time_str = format_time(timestamp)
            print(f"[Chat Logger] 记录 {role_label} 消息 @ {time_str}")

            already_logged += 1

        logged_counts[track_key] = already_logged


def scan_sessions():
    """扫描所有 session 文件"""
    pattern = os.path.join(SESSION_DIR, "*.json")
    for filepath in glob.glob(pattern):
        process_session_file(filepath)


def initialize_existing():
    """启动时标记已有消息为已记录（避免重复写入历史）"""
    pattern = os.path.join(SESSION_DIR, "*.json")

    for filepath in glob.glob(pattern):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            continue

        sessions = data.get("sessions", {})
        for session_id, session_data in sessions.items():
            history = session_data.get("history", [])
            track_key = f"{filepath}:{session_id}"
            logged_counts[track_key] = len(history)

    print(f"[Chat Logger] 已标记 {sum(logged_counts.values())} 条历史消息，不会重复记录")


def main():
    print(f"[Chat Logger] 对话记录器启动")
    print(f"[Chat Logger] Session 目录: {SESSION_DIR}")
    print(f"[Chat Logger] 对话记录目录: {CHAT_LOG_DIR}")
    print(f"[Chat Logger] 轮询间隔: {POLL_INTERVAL}s")

    while not os.path.exists(SESSION_DIR):
        print(f"[Chat Logger] 等待 session 目录创建: {SESSION_DIR}")
        time.sleep(5)

    initialize_existing()
    print(f"[Chat Logger] 开始监控新消息...")

    while True:
        try:
            scan_sessions()
        except Exception as e:
            print(f"[Chat Logger] 扫描出错: {e}")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[Chat Logger] 已停止")