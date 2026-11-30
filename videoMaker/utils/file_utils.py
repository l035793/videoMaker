"""
工具函数
"""

import os
import re
from datetime import datetime
from typing import Dict
from logger import setup_logger
from exceptions import ValidationError, FileSystemError
from constants import MAX_FILENAME_LENGTH

logger = setup_logger()


def sanitize_filename(filename: str) -> str:
    """
    清理文件名，移除非法字符
    
    Args:
        filename: 原始文件名
        
    Returns:
        清理后的文件名
        
    Raises:
        ValidationError: 文件名为空或清理后为空
    """
    if not filename:
        raise ValidationError("文件名不能为空")
    
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    if len(filename) > MAX_FILENAME_LENGTH:
        filename = filename[:MAX_FILENAME_LENGTH]
    
    if not filename.strip():
        raise ValidationError("清理后的文件名为空")
    
    return filename


def create_project_dir(title: str) -> str:
    """
    根据标题创建项目目录
    
    Args:
        title: 项目标题
        
    Returns:
        项目目录路径
        
    Raises:
        ValidationError: 标题无效
        FileSystemError: 目录创建失败
    """
    try:
        from config import OUTPUT_BASE_DIR

        dir_name = sanitize_filename(title)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_dir = os.path.join(OUTPUT_BASE_DIR, f"{timestamp}_{dir_name}")

        os.makedirs(project_dir, exist_ok=True)
        os.makedirs(os.path.join(project_dir, "images"), exist_ok=True)

        logger.info(f"创建项目目录: {project_dir}")
        return project_dir

    except (ValidationError, FileSystemError):
        raise
    except OSError as e:
        logger.error(f"创建项目目录失败: {e}")
        raise FileSystemError(f"创建项目目录失败: {e}") from e


def get_project_paths(project_dir: str) -> Dict[str, str]:
    """
    获取项目所有文件路径
    
    Args:
        project_dir: 项目目录路径
        
    Returns:
        包含所有文件路径的字典
        
    Raises:
        ValidationError: 项目目录不存在
    """
    if not project_dir or not os.path.exists(project_dir):
        raise ValidationError(f"项目目录不存在: {project_dir}")
    
    return {
        "story": os.path.join(project_dir, "story.json"),
        "audio": os.path.join(project_dir, "audio.mp3"),
        "subtitle": os.path.join(project_dir, "subtitles.srt"),
        "video": os.path.join(project_dir, "final_video.mp4"),
        "images_dir": os.path.join(project_dir, "images")
    }
