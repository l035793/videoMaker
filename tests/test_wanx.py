#!/usr/bin/env python3
"""
测试通义万相图片生成 API
"""

import sys
import os
import pytest

# 添加 videoMaker 到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'videoMaker'))

from services.image import QwenWanxAPI
from config import load_config


def test_wanx():
    """测试通义万相图片生成"""
    print("=" * 50)
    print("测试通义万相图片生成 API")
    print("=" * 50)

    # 加载配置
    config = load_config("config/config.yaml")

    # 获取 API Key
    api_key = config.get('story', {}).get('qwen_api_key')

    if not api_key:
        pytest.skip(
            "未配置通义千问 API Key（请在 config/config.yaml 的 story 中设置 qwen_api_key）"
        )
    if os.getenv("RUN_LIVE_IMAGE_TESTS") != "1":
        pytest.skip("联网集成测试默认跳过，设置 RUN_LIVE_IMAGE_TESTS=1 后运行")

    print("✅ 已读取 API Key")

    # 创建 API 实例
    wanx = QwenWanxAPI(api_key)

    # 测试生成图片
    print()
    print("开始测试生成图片...")
    print("-" * 50)

    output_path = "output/test_wanx.jpg"
    prompt = "一个温馨的家庭场景，中国风格，温暖的灯光"

    try:
        result = wanx.generate_image(prompt, output_path)

        assert result, "生成失败，返回空路径"
        print("\n✅ 测试成功！")
        print(f"图片已保存到: {result}")

        # 检查文件
        assert os.path.exists(result), "输出图片文件不存在"
        file_size = os.path.getsize(result)
        print(f"文件大小: {file_size} bytes")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    test_wanx()
    sys.exit(0)
