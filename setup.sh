#!/bin/bash
# 飞书 x Claude Code 对话记录系统 - 安装脚本
# 在 Linux 服务器上运行此脚本完成部署

set -e

echo "========================================="
echo " 飞书 x Claude Code 对话记录系统安装"
echo "========================================="

# 1. 创建目录
INSTALL_DIR="$HOME/cc-connect-chatlogger"
LOG_DIR="$HOME/cc-connect-chatlogs"
mkdir -p "$INSTALL_DIR"
mkdir -p "$LOG_DIR"

# 2. 复制脚本
cp chat_logger.py "$INSTALL_DIR/chat_logger.py"
cp daily_summary.py "$INSTALL_DIR/daily_summary.py"
chmod +x "$INSTALL_DIR/chat_logger.py"
chmod +x "$INSTALL_DIR/daily_summary.py"

echo "[1/3] 脚本已复制到 $INSTALL_DIR"

# 3. 创建 systemd 用户服务（对话记录器后台运行）
SERVICE_DIR="$HOME/.config/systemd/user"
mkdir -p "$SERVICE_DIR"

cat > "$SERVICE_DIR/chat-logger.service" << EOF
[Unit]
Description=Feishu x Claude Code Chat Logger
After=network.target

[Service]
Type=simple
ExecStart=$(which python3) $INSTALL_DIR/chat_logger.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable chat-logger.service
systemctl --user start chat-logger.service

echo "[2/3] 对话记录器服务已启动"

# 4. 设置 cron 定时任务（每天 00:00 生成总结）
CRON_CMD="0 0 * * * $(which python3) $INSTALL_DIR/daily_summary.py >> $LOG_DIR/summary.log 2>&1"

# 检查是否已存在该 cron 任务
(crontab -l 2>/dev/null | grep -v "daily_summary.py"; echo "$CRON_CMD") | crontab -

echo "[3/3] 每日总结定时任务已设置（每天 00:00）"

echo ""
echo "========================================="
echo " 安装完成！"
echo "========================================="
echo ""
echo "对话记录保存位置: $LOG_DIR"
echo "  每天生成一个文件，如: 2026-03-24.md"
echo ""
echo "常用命令:"
echo "  查看今天的对话记录:"
echo "    cat $LOG_DIR/$(date +%Y-%m-%d).md"
echo ""
echo "  查看记录器状态:"
echo "    systemctl --user status chat-logger"
echo ""
echo "  手动触发总结（测试用）:"
echo "    python3 $INSTALL_DIR/daily_summary.py"
echo ""
echo "  查看定时任务:"
echo "    crontab -l"
echo ""
echo "  停止记录器:"
echo "    systemctl --user stop chat-logger"
echo ""
echo "  卸载全部:"
echo "    systemctl --user stop chat-logger"
echo "    systemctl --user disable chat-logger"
echo "    rm $SERVICE_DIR/chat-logger.service"
echo "    crontab -l | grep -v daily_summary.py | crontab -"
echo "========================================="
