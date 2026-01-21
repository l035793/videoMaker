"""
配置文件 - 方便替换不同的服务
"""

import os
import yaml
from typing import Dict, Any

# 默认配置
DEFAULT_CONFIG = {
    "tts": {
        "service": "edge",
        "voices": {
            "女声-温柔": "zh-CN-XiaoxiaoNeural",
            "女声-亲切": "zh-CN-XiaoyiNeural",
            "男声-沉稳": "zh-CN-YunxiNeural",
            "男声-温和": "zh-CN-YunjianNeural",
        }
    },
    "image": {
        "service": "pollinations",
        "api_url": "https://image.pollinations.ai/prompt/",
        "width": 1080,
        "height": 1920,
        "cache_enabled": True,
        "parallel_workers": 3
    },
    "video": {
        "width": 1080,
        "height": 1920,
        "fps": 30,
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


# 加载配置
_config = load_config()

# TTS 服务配置
TTS_SERVICE = _config["tts"]["service"]
TTS_CONFIG = {"edge": {"voices": _config["tts"]["voices"]}}

# 图片生成服务配置
IMAGE_SERVICE = _config["image"]["service"]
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

