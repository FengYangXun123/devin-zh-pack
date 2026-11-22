#!/bin/bash
# Devin-zh-pack launcher (macOS double-click entry; Finder opens Terminal).
# Command-line users can run: python3 install.py --kernel
cd "$(dirname "$0")" || exit 2

if ! command -v python3 >/dev/null 2>&1; then
  echo "[X] python3 not found. macOS will prompt to install the Command Line"
  echo "    Tools on first use -- accept it, then double-click this file again,"
  echo "    or run directly: python3 install.py --kernel"
  exit 2
fi

python3 install.py --menu "$@"
status=$?
echo
echo "结束（退出码 $status）。可关闭本窗口。"
exit $status
