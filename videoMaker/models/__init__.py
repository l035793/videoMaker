"""
数据模型（可选的类型化视图；当前主流程使用 dict，未依赖本包）
"""
from .story import Story, Scene
from .config import VideoConfig, TTSConfig, ImageConfig

__all__ = ['Story', 'Scene', 'VideoConfig', 'TTSConfig', 'ImageConfig']
