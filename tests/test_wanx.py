#!/usr/bin/env python3
"""
测试通义万相图片生成 API
"""

import sys
import os

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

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
        print("❌ 未配置通义千问 API Key")
        return False
    
    print(f"✅ 已读取 API Key: {api_key[:10]}...")
    
    # 创建 API 实例
    wanx = QwenWanxAPI(api_key)
    
    # 测试生成图片
    print("\n开始测试生成图片...")
    print("-" * 50)
    
    output_path = "output/test_wanx.jpg"
    prompt = "一个温馨的家庭场景，中国风格，温暖的灯光"
    
    try:
        result = wanx.generate_image(prompt, output_path)
        
        if result:
            print("\n✅ 测试成功！")
            print(f"图片已保存到: {result}")
            
            # 检查文件
            if os.path.exists(result):
                file_size = os.path.getsize(result)
                print(f"文件大小: {file_size} bytes")
            
            return True
        else:
            print("\n❌ 生成失败，返回 None")
            return False
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_wanx()
    sys.exit(0 if success else 1)
