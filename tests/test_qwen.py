#!/usr/bin/env python3
"""
测试阿里云百炼 API 接口
"""

import sys
import os
import pytest

# 添加 videoMaker 到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'videoMaker'))

from services.llm import DashScopeLLM
from config import load_config


def test_dashscope():
    """测试阿里云百炼接口"""
    print("=" * 50)
    print("测试阿里云百炼 API 接口")
    print("=" * 50)

    # 加载配置
    config = load_config("config/config.yaml")

    # 获取 API Key 和模型
    story_config = config.get('story', {})
    api_key = story_config.get('qwen_api_key')
    model = story_config.get('llm_model', 'deepseek-v3.2')

    if not api_key:
        pytest.skip(
            "未配置阿里云百炼 API Key（请在 config/config.yaml 的 story 中设置 qwen_api_key）"
        )
    if os.getenv("RUN_LIVE_LLM_TESTS") != "1":
        pytest.skip("联网集成测试默认跳过，设置 RUN_LIVE_LLM_TESTS=1 后运行")

    print("✅ 已读取 API Key")
    print(f"✅ 使用模型: {model}")

    # 创建 LLM 实例
    llm = DashScopeLLM(api_key, model)

    # 测试生成故事
    print()
    print("开始测试生成故事...")
    print("-" * 50)

    try:
        story = llm.generate_story(
            story_type="逆袭爽文",
            keywords="婆婆,离婚,创业",
            num_scenes=3
        )

        assert isinstance(story, dict), "返回结果不是 dict"
        assert story.get('title'), "标题为空"
        assert story.get('content'), "内容为空"
        assert story.get('keywords') is not None, "关键词缺失"

        print()
        print("✅ 测试成功！")
        print()
        print("生成的故事:")
        print("-" * 50)
        print(f"标题: {story['title']}")
        print("\n内容:")
        print(story['content'])
        print(f"\n关键词: {story['keywords']}")
        print("-" * 50)

        # 验证场景分割
        scenes = story['content'].split("\n\n")
        print(f"\n✅ 场景数量: {len(scenes)}")
        for i, scene in enumerate(scenes, 1):
            print(f"\n场景 {i} ({len(scene)} 字):")
            print(scene[:100] + "..." if len(scene) > 100 else scene)

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        raise


if __name__ == "__main__":
    test_dashscope()
    sys.exit(0)
