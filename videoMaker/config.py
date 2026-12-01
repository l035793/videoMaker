"""
配置文件 - 方便替换不同的服务
"""

import os
import copy
import yaml
from typing import Dict, Any
from exceptions import ConfigError
from constants import (
    VOICE_MAPPING, IMAGE_WIDTH, IMAGE_HEIGHT, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS,
    DEFAULT_PARALLEL_WORKERS,
)

# 默认配置
DEFAULT_CONFIG = {
    "tts": {
        "service": "edge",
        "default_voice": "女声-温柔",
        "voices": VOICE_MAPPING
    },
    "story": {
        # 与 config.yaml.example 保持一致：默认关闭 LLM，需显式开启
        "use_llm": False,
        # auto: 先试 DashScope 再试 OpenAI，兼容只配置单一 Key 的用户
        "llm_service": "auto",
        "llm_model": "deepseek-v3.2",
    },
    "image": {
        "service": "multi",  # 默认使用多 API 自动降级
        "api_url": "https://image.pollinations.ai/prompt/",
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "cache_enabled": True,
        "parallel_workers": DEFAULT_PARALLEL_WORKERS,
        # Pollinations 请求间隔（秒）。默认 0 不做固定等待；被限时可设置 1.5 之类值
        "request_interval": 0.0
    },
    "video": {
        "width": VIDEO_WIDTH,
        "height": VIDEO_HEIGHT,
        "fps": VIDEO_FPS,
        "codec": "libx264",
        "audio_codec": "aac",
        "preset": "faster",
        "threads": 4,
        "use_ffmpeg_subtitle": False,
        # 留空表示自动探测系统中文字体；也可显式指定字体文件路径
        "subtitle_font": "",
        "subtitle_font_size": 48,
        # 图片适配模式: cover（等比缩放后居中裁剪，默认，避免变形）或 stretch（拉伸填满）
        "image_fit_mode": "cover"
    },
    "output": {
        "base_dir": "output",
        "cache_dir": "output/.cache"
    },
    "defaults": {
        "story_type": None,
        "num_images": 3,
        "voice": "女声-温柔",
    }
}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    递归合并字典：仅当两边的值都是 dict 时才递归，否则以 override 为准。

    Args:
        base: 基础配置（默认值）
        override: 用户配置

    Returns:
        合并后的新字典（不修改入参）
    """
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


# 配置缓存，避免重复加载
_config_cache: Dict[str, Dict[str, Any]] = {}


def load_config(config_path: str = "config/config.yaml", use_cache: bool = False) -> Dict[str, Any]:
    """
    加载配置文件。

    Args:
        config_path: 配置文件路径
        use_cache: 是否复用已加载的配置（默认 False，保持原有语义）

    Returns:
        合并默认值后的完整配置字典

    Raises:
        ConfigError: 配置文件加载失败
    """
    cache_key = config_path or ""
    if use_cache and cache_key in _config_cache:
        return copy.deepcopy(_config_cache[cache_key])

    try:
        candidate_paths = []
        if config_path:
            candidate_paths.append(config_path)
        candidate_paths.extend(["config/config.yaml", "config.yaml"])

        config_file = None
        for path in candidate_paths:
            if os.path.exists(path):
                config_file = path
                break

        config = copy.deepcopy(DEFAULT_CONFIG)
        if config_file:
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f) or {}
            config = _deep_merge(config, user_config)

        if use_cache:
            _config_cache[cache_key] = copy.deepcopy(config)
        return config
    except Exception as e:
        raise ConfigError(f"配置文件加载失败: {e}") from e


def get_config() -> Dict[str, Any]:
    """
    获取缓存的完整配置（模块初始化时加载一次）。

    Returns:
        配置字典的深拷贝，调用方可安全修改
    """
    return load_config(use_cache=True)


# 加载配置（保持模块级导出，兼容现有 import 方式）
_config = get_config()

# TTS 服务配置
TTS_SERVICE = _config["tts"]["service"]
TTS_CONFIG = {"edge": {"voices": _config["tts"]["voices"]}}

# 图片生成服务配置
IMAGE_SERVICE = _config["image"].get("service", "multi")  # 默认使用多 API
IMAGE_CONFIG = {
    "pollinations": {
        "api_url": _config["image"]["api_url"],
        "width": _config["image"]["width"],
        "height": _config["image"]["height"],
        "request_interval": _config["image"].get("request_interval", 0.0),
    }
}
IMAGE_PARALLEL_WORKERS = _config["image"].get("parallel_workers", DEFAULT_PARALLEL_WORKERS)
IMAGE_CACHE_ENABLED = _config["image"].get("cache_enabled", True)

# 视频配置
VIDEO_CONFIG = _config["video"]

# 输出目录配置
OUTPUT_BASE_DIR = _config["output"]["base_dir"]
# 图片缓存目录
IMAGE_CACHE_DIR = os.path.join(_config["output"]["cache_dir"], "images")
