#!/usr/bin/env python3
"""
每日对话总结脚本
在每天深夜 00:00 运行，读取当天（实际是前一天）的对话记录，
调用 Claude API 生成总结，追加到文件末尾。
"""

import os
import sys
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# ============ 配置 ============
CHAT_LOG_DIR = os.path.expanduser("~/cc-connect-chatlogs")
# ==============================


def get_yesterday_file():
    """获取昨天的对话记录文件（因为在 00:00 运行，总结的是前一天的内容）"""
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    return os.path.join(CHAT_LOG_DIR, f"{yesterday}.md"), yesterday


def summarize_with_claude_code(content, date_str):
    """使用 claude 命令行生成总结"""
    prompt = f"""请用中文总结以下 {date_str} 的飞书 x Claude Code 对话记录。
总结要求：
1. 概述当天主要讨论了哪些话题
2. 列出完成了哪些任务
3. 有哪些待办事项或未解决的问题
4. 简要统计对话轮数

对话内容如下：
---
{content}
---

请直接输出总结，不要有多余的开头。"""

    try:
        result = subprocess.run(
            ["claude", "--print", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
        else:
            return f"（自动总结生成失败: {result.stderr.strip()}）"
    except subprocess.TimeoutExpired:
        return "（自动总结超时）"
    except FileNotFoundError:
        return "（未找到 claude 命令，请确认 Claude Code 已安装）"
    except Exception as e:
        return f"（自动总结出错: {str(e)}）"


def main():
    filepath, date_str = get_yesterday_file()

    # 检查文件是否存在
    if not os.path.exists(filepath):
        print(f"[Summary] {date_str} 没有对话记录，跳过总结")
        return

    # 读取对话内容
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 检查是否已经有总结了（避免重复）
    if "## 每日总结" in content:
        print(f"[Summary] {date_str} 已存在总结，跳过")
        return

    # 检查内容是否为空（只有标题没有实际对话）
    lines = [l for l in content.strip().split("\n") if l.strip() and not l.startswith("#")]
    if len(lines) < 2:
        print(f"[Summary] {date_str} 对话内容太少，跳过总结")
        return

    print(f"[Summary] 正在为 {date_str} 生成对话总结...")

    # 生成总结
    summary = summarize_with_claude_code(content, date_str)

    # 追加总结到文件末尾
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(f"\n\n---\n\n## 每日总结\n\n")
        f.write(f"_生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n\n")
        f.write(summary)
        f.write("\n")

    print(f"[Summary] {date_str} 总结已生成并保存")


if __name__ == "__main__":
    main()
