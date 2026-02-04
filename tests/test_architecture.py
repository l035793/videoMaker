#!/usr/bin/env python3
"""
架构测试脚本
测试新的异常、常量和数据模型
"""

import sys
sys.path.insert(0, 'videoMaker')

from exceptions import *
from constants import *
from models import Story, Scene, VideoConfig, TTSConfig, ImageConfig

def test_exceptions():
    """测试异常类"""
    print("🧪 测试异常类...")
    
    # 测试基础异常
    try:
        raise VideoMakerError("测试基础异常")
    except VideoMakerError as e:
        print(f"  ✅ VideoMakerError: {e}")
    
    # 测试配置异常
    try:
        raise ConfigError("测试配置异常")
    except ConfigError as e:
        print(f"  ✅ ConfigError: {e}")
    
    # 测试验证异常
    try:
        raise ValidationError("测试验证异常")
    except ValidationError as e:
        print(f"  ✅ ValidationError: {e}")
    
    print()

def test_constants():
    """测试常量"""
    print("🧪 测试常量...")
    print(f"  ✅ 故事类型: {STORY_TYPES}")
    print(f"  ✅ 语音类型: {VOICE_TYPES}")
    print(f"  ✅ 图片尺寸: {IMAGE_WIDTH}x{IMAGE_HEIGHT}")
    print(f"  ✅ 视频尺寸: {VIDEO_WIDTH}x{VIDEO_HEIGHT}")
    print(f"  ✅ 缓存目录: {CACHE_DIR}")
    print(f"  ✅ 并发数: {DEFAULT_PARALLEL_WORKERS}")
    print()

def test_models():
    """测试数据模型"""
    print("🧪 测试数据模型...")
    
    # 测试 Scene
    scene = Scene(
        description="一个温馨的家庭场景",
        image_prompt="warm family scene"
    )
    print(f"  ✅ Scene: {scene.description}")
    
    # 测试 Story
    story = Story(
        title="测试故事",
        scenes=[scene]
    )
    print(f"  ✅ Story: {story.title}")
    
    # 测试序列化
    story_dict = story.to_dict()
    print(f"  ✅ Story.to_dict(): {story_dict['title']}")
    
    # 测试反序列化
    story2 = Story.from_dict(story_dict)
    print(f"  ✅ Story.from_dict(): {story2.title}")
    
    # 测试配置模型
    tts_config = TTSConfig(service="edge", voice="zh-CN-XiaoxiaoNeural")
    print(f"  ✅ TTSConfig: {tts_config.service}")
    
    image_config = ImageConfig(width=1080, height=1920)
    print(f"  ✅ ImageConfig: {image_config.width}x{image_config.height}")
    
    video_config = VideoConfig(fps=30, preset="faster")
    print(f"  ✅ VideoConfig: {video_config.fps}fps, {video_config.preset}")
    
    print()

def test_services():
    """测试服务模块"""
    print("🧪 测试服务模块...")
    
    from services.tts import get_tts_service
    from services.image import get_image_service
    from services.subtitle import SubtitleGenerator
    from services.video import VideoComposer
    
    # 测试 TTS 服务
    try:
        tts = get_tts_service()
        print(f"  ✅ TTS 服务: {tts.__class__.__name__}")
    except Exception as e:
        print(f"  ❌ TTS 服务失败: {e}")
    
    # 测试图片服务
    try:
        image = get_image_service()
        print(f"  ✅ 图片服务: {image.__class__.__name__}")
    except Exception as e:
        print(f"  ❌ 图片服务失败: {e}")
    
    # 测试字幕服务
    try:
        subtitle = SubtitleGenerator()
        print(f"  ✅ 字幕服务: {subtitle.__class__.__name__}")
    except Exception as e:
        print(f"  ❌ 字幕服务失败: {e}")
    
    # 测试视频服务
    try:
        video = VideoComposer()
        print(f"  ✅ 视频服务: {video.__class__.__name__}")
    except Exception as e:
        print(f"  ❌ 视频服务失败: {e}")
    
    print()

def test_validation():
    """测试参数验证"""
    print("🧪 测试参数验证...")
    
    from auto_generate import validate_params
    
    # 测试有效参数
    try:
        validate_params("逆袭爽文", "女声-温柔", 3)
        print("  ✅ 有效参数验证通过")
    except ValidationError as e:
        print(f"  ❌ 有效参数验证失败: {e}")
    
    # 测试无效故事类型
    try:
        validate_params("无效类型", "女声-温柔", 3)
        print("  ❌ 应该抛出 ValidationError")
    except ValidationError as e:
        print(f"  ✅ 捕获到无效故事类型: {e}")
    
    # 测试无效语音类型
    try:
        validate_params("逆袭爽文", "无效语音", 3)
        print("  ❌ 应该抛出 ValidationError")
    except ValidationError as e:
        print(f"  ✅ 捕获到无效语音类型: {e}")
    
    # 测试无效图片数量
    try:
        validate_params("逆袭爽文", "女声-温柔", 20)
        print("  ❌ 应该抛出 ValidationError")
    except ValidationError as e:
        print(f"  ✅ 捕获到无效图片数量: {e}")
    
    print()

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 开始架构测试")
    print("=" * 60)
    print()
    
    test_exceptions()
    test_constants()
    test_models()
    test_services()
    test_validation()
    
    print("=" * 60)
    print("✅ 所有测试完成！")
    print("=" * 60)

if __name__ == "__main__":
    main()
