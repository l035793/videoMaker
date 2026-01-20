"""
配置文件 - 方便替换不同的服务
"""

# TTS 服务配置
TTS_SERVICE = "edge"  # 可选: edge, azure, aliyun
TTS_CONFIG = {
    "edge": {
        "voices": {
            "女声-温柔": "zh-CN-XiaoxiaoNeural",
            "女声-亲切": "zh-CN-XiaoyiNeural",
            "男声-沉稳": "zh-CN-YunxiNeural",
            "男声-温和": "zh-CN-YunjianNeural",
        }
    }
}

# 图片生成服务配置
IMAGE_SERVICE = "pollinations"  # 可选: pollinations, stable_diffusion, local
IMAGE_CONFIG = {
    "pollinations": {
        "api_url": "https://image.pollinations.ai/prompt/",
        "width": 1080,
        "height": 1920
    }
}

# 视频配置
VIDEO_CONFIG = {
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "codec": "libx264",
    "audio_codec": "aac"
}

# 输出目录配置
OUTPUT_BASE_DIR = "output"
