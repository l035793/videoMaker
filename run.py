#!/usr/bin/env python3
"""
启动脚本 - 简化命令行调用
"""

import sys
import os

# 添加 videoMaker 目录到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'videoMaker'))

# 导入并运行主程序
from auto_generate import main

if __name__ == "__main__":
    main()
