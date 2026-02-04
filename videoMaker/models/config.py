"""
配置相关数据模型
"""
from dataclasses import dataclass


@dataclass
class TTSConfig:
    """TTS 配置"""
    service: str = "edge"
    voice: str = "zh-CN-XiaoxiaoNeural"


@dataclass
class ImageConfig:
    """图片生成配置"""
    width: int = 1080
    height: int = 1920
    parallel_workers: int = 3
    cache_enabled: bool = True


@dataclass
class VideoConfig:
    """视频配置"""
    width: int = 1080
    height: int = 1920
    fps: int = 30
    preset: str = "faster"
    threads: int = 4
