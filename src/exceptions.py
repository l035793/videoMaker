"""
自定义异常类
统一项目中的错误处理
"""


class MakeMoneyError(Exception):
    """基础异常类"""
    pass


class ConfigError(MakeMoneyError):
    """配置相关错误"""
    pass


class StoryGenerationError(MakeMoneyError):
    """故事生成错误"""
    pass


class TTSError(MakeMoneyError):
    """TTS 服务错误"""
    pass


class ImageGenerationError(MakeMoneyError):
    """图片生成错误"""
    pass


class VideoCompositionError(MakeMoneyError):
    """视频合成错误"""
    pass


class SubtitleGenerationError(MakeMoneyError):
    """字幕生成错误"""
    pass


class ValidationError(MakeMoneyError):
    """参数验证错误"""
    pass


class ResumeError(MakeMoneyError):
    """断点续传错误"""
    pass
