"""
配置文件 - 方便替换不同的服务
"""

import os
import yaml
from typing import Dict, Any
from exceptions import ConfigError
from constants import VOICE_MAPPING, IMAGE_WIDTH, IMAGE_HEIGHT, VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS

# 默认配置
DEFAULT_CONFIG = {
    "tts": {
        "service": "edge",
        "voices": VOICE_MAPPING
    },
    "image": {
        "service": "multi",  # 默认使用多 API 自动降级
        "api_url": "https://image.pollinations.ai/prompt/",
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "cache_enabled": True,
        "parallel_workers": 3
    },
    "video": {
        "width": VIDEO_WIDTH,
        "height": VIDEO_HEIGHT,
        "fps": VIDEO_FPS,
        "codec": "libx264",
        "audio_codec": "aac",
        "preset": "faster",
        "threads": 4,
        "use_ffmpeg_subtitle": False
    },
    "output": {
        "base_dir": "output",
        "cache_dir": "output/.cache"
    }
}


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """加载配置文件"""
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f)
                # 合并配置
                config = DEFAULT_CONFIG.copy()
                for key, value in user_config.items():
                    if isinstance(value, dict) and key in config:
                        config[key].update(value)
                    else:
                        config[key] = value
                return config
        return DEFAULT_CONFIG
    except Exception as e:
        raise ConfigError(f"配置文件加载失败: {e}")


# 加载配置
_config = load_config()

# TTS 服务配置
TTS_SERVICE = _config["tts"]["service"]
TTS_CONFIG = {"edge": {"voices": _config["tts"]["voices"]}}

# 图片生成服务配置
IMAGE_SERVICE = _config["image"].get("service", "multi")  # 默认使用多 API
IMAGE_CONFIG = {
    "pollinations": {
        "api_url": _config["image"]["api_url"],
        "width": _config["image"]["width"],
        "height": _config["image"]["height"]
    }
}

# 视频配置
VIDEO_CONFIG = _config["video"]

# 输出目录配置
OUTPUT_BASE_DIR = _config["output"]["base_dir"]

