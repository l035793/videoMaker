"""
常量定义
集中管理项目中的所有常量
"""

# 故事类型
STORY_TYPES = ["逆袭爽文", "温情感人", "悬疑反转", "邻里纠纷", "童话故事", "少儿英语"]

# 语音类型
VOICE_TYPES = ["女声-温柔", "女声-亲切", "男声-沉稳", "男声-温和"]

# 语音映射
VOICE_MAPPING = {
    "女声-温柔": "zh-CN-XiaoxiaoNeural",
    "女声-亲切": "zh-CN-XiaoyiNeural",
    "男声-沉稳": "zh-CN-YunxiNeural",
    "男声-温和": "zh-CN-YunjianNeural",
}

# 图片配置
IMAGE_WIDTH = 1080
IMAGE_HEIGHT = 1920
DEFAULT_IMAGE_COUNT = 3
MIN_IMAGE_COUNT = 1
MAX_IMAGE_COUNT = 10

# 视频配置
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30

# 文件名限制
MAX_FILENAME_LENGTH = 50

# 缓存配置
CACHE_DIR = "output/.cache/images"

# 日志配置
LOG_DIR = "logs"
LOG_DATE_FORMAT = "%Y%m%d"

# 输出配置
OUTPUT_DIR = "output"
PROJECT_DIR_FORMAT = "%Y%m%d_%H%M%S"

# 字幕配置
SUBTITLE_CHARS_PER_SECOND = 4  # 估算语速：每秒4个字

# 重试配置
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

# 并发配置
DEFAULT_PARALLEL_WORKERS = 3
