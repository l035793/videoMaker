"""
工具函数
"""

import os
import re
from datetime import datetime


def sanitize_filename(filename):
    """清理文件名，移除非法字符"""
    # 移除或替换非法字符
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # 限制长度
    if len(filename) > 50:
        filename = filename[:50]
    return filename


def create_project_dir(title):
    """根据标题创建项目目录"""
    from config import OUTPUT_BASE_DIR
    
    # 清理标题作为目录名
    dir_name = sanitize_filename(title)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_dir = os.path.join(OUTPUT_BASE_DIR, f"{timestamp}_{dir_name}")
    
    # 创建目录结构
    os.makedirs(project_dir, exist_ok=True)
    os.makedirs(os.path.join(project_dir, "images"), exist_ok=True)
    
    return project_dir


def get_project_paths(project_dir):
    """获取项目所有文件路径"""
    return {
        "story": os.path.join(project_dir, "story.json"),
        "audio": os.path.join(project_dir, "audio.mp3"),
        "subtitle": os.path.join(project_dir, "subtitles.srt"),
        "video": os.path.join(project_dir, "final_video.mp4"),
        "images_dir": os.path.join(project_dir, "images")
    }
