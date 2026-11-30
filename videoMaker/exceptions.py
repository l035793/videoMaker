"""
自定义异常类
统一项目中的错误处理
"""


class VideoMakerError(Exception):
    """基础异常类"""
    pass


class ConfigError(VideoMakerError):
    """配置相关错误"""
    pass


class StoryGenerationError(VideoMakerError):
    """故事生成错误"""
    pass


class TTSError(VideoMakerError):
    """TTS 服务错误"""
    pass


class ImageGenerationError(VideoMakerError):
    """图片生成错误"""
    pass


class VideoCompositionError(VideoMakerError):
    """视频合成错误"""
    pass


class SubtitleGenerationError(VideoMakerError):
    """字幕生成错误"""
    pass


class ValidationError(VideoMakerError):
    """参数验证错误"""
    pass


class ResumeError(VideoMakerError):
    """断点续传错误"""
    pass


class FileSystemError(VideoMakerError):
    """文件系统操作错误"""
    pass
