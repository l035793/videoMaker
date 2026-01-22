#!/usr/bin/env python3
"""
测试阿里云百炼 API 接口
"""

import sys
import os

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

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
        print("❌ 未配置阿里云百炼 API Key")
        print("\n请在 config/config.yaml 中配置:")
        print("  story:")
        print("    qwen_api_key: sk-你的密钥")
        print("    llm_model: deepseek-v3.2")
        return False
    
    print(f"✅ 已读取 API Key: {api_key[:10]}...")
    print(f"✅ 使用模型: {model}")
    
    # 创建 LLM 实例
    llm = DashScopeLLM(api_key, model)
    
    # 测试生成故事
    print("\n开始测试生成故事...")
    print("-" * 50)
    
    try:
        story = llm.generate_story(
            story_type="逆袭爽文",
            keywords="婆婆,离婚,创业",
            num_scenes=3
        )
        
        print("\n✅ 测试成功！")
        print("\n生成的故事:")
        print("-" * 50)
        print(f"标题: {story['title']}")
        print(f"\n内容:\n{story['content']}")
        print(f"\n关键词: {story['keywords']}")
        print("-" * 50)
        
        # 验证场景分割
        scenes = story['content'].split('\n\n')
        print(f"\n✅ 场景数量: {len(scenes)}")
        for i, scene in enumerate(scenes, 1):
            print(f"\n场景 {i} ({len(scene)} 字):")
            print(scene[:100] + "..." if len(scene) > 100 else scene)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        return False

if __name__ == "__main__":
    success = test_dashscope()
    sys.exit(0 if success else 1)
