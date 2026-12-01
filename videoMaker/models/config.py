"""
配置相关数据模型（可选的强类型视图）

业务代码目前使用 dict 配置（见 config.py / DEFAULT_CONFIG）。
这些 dataclass 仅作为可选的类型化视图/示例保留，默认值直接取自 DEFAULT_CONFIG，
避免两处硬编码产生漂移。
"""
from dataclasses import dataclass

try:
    from config import DEFAULT_CONFIG
except ImportError:  # pragma: no cover - 当以包方式导入时
    from videoMaker.config import DEFAULT_CONFIG

_tts = DEFAULT_CONFIG.get("tts", {})
_image = DEFAULT_CONFIG.get("image", {})
_video = DEFAULT_CONFIG.get("video", {})


@dataclass
class TTSConfig:
    """TTS 配置（默认值来源于 DEFAULT_CONFIG）"""
    service: str = _tts.get("service", "edge")
    # 保留原有的 Voice ID 默认值，兼容既有调用方
    voice: str = "zh-CN-XiaoxiaoNeural"


@dataclass
class ImageConfig:
    """图片生成配置（默认值来源于 DEFAULT_CONFIG）"""
    width: int = _image.get("width", 1080)
    height: int = _image.get("height", 1920)
    parallel_workers: int = _image.get("parallel_workers", 3)
    cache_enabled: bool = _image.get("cache_enabled", True)


@dataclass
class VideoConfig:
    """视频配置（默认值来源于 DEFAULT_CONFIG）"""
    width: int = _video.get("width", 1080)
    height: int = _video.get("height", 1920)
    fps: int = _video.get("fps", 30)
    preset: str = _video.get("preset", "faster")
    threads: int = _video.get("threads", 4)
