"""
图片生成服务接口 - 方便替换不同的图片生成服务
"""

import requests
import os
import time
from abc import ABC, abstractmethod
from PIL import Image, ImageDraw, ImageFont
from config import IMAGE_SERVICE, IMAGE_CONFIG


class ImageGeneratorBase(ABC):
    """图片生成服务基类"""
    
    @abstractmethod
    def generate_image(self, prompt, output_path):
        """生成单张图片"""
        pass


class PollinationsAI(ImageGeneratorBase):
    """Pollinations AI 实现"""
    
    def __init__(self):
        self.config = IMAGE_CONFIG["pollinations"]
    
    def generate_image(self, prompt, output_path, max_retries=3):
        url = f"{self.config['api_url']}{requests.utils.quote(prompt)}"
        params = {
            "width": self.config["width"],
            "height": self.config["height"],
            "nologo": "true"
        }
        
        for attempt in range(max_retries):
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.status_code == 200:
                    os.makedirs(os.path.dirname(output_path), exist_ok=True)
                    with open(output_path, 'wb') as f:
                        f.write(response.content)
                    return output_path
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"⚠️  第 {attempt + 1} 次失败，{2} 秒后重试...")
                    time.sleep(2)
                else:
                    print(f"❌ 生成失败: {str(e)[:50]}")
        return None
    
    def generate_simple_cover(self, title, keywords, output_path):
        """生成简单文字封面（备用）"""
        img = Image.new('RGB', (1080, 1920), color=(50, 50, 80))
        draw = ImageDraw.Draw(img)
        
        try:
            font_title = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 80)
            font_keywords = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 40)
        except:
            font_title = ImageFont.load_default()
            font_keywords = ImageFont.load_default()
        
        title_bbox = draw.textbbox((0, 0), title, font=font_title)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (1080 - title_width) // 2
        draw.text((title_x, 800), title, fill=(255, 255, 255), font=font_title)
        
        keywords_bbox = draw.textbbox((0, 0), keywords, font=font_keywords)
        keywords_width = keywords_bbox[2] - keywords_bbox[0]
        keywords_x = (1080 - keywords_width) // 2
        draw.text((keywords_x, 1000), keywords, fill=(200, 200, 200), font=font_keywords)
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        img.save(output_path)
        return output_path


# 工厂函数
def get_image_service():
    """获取图片生成服务实例"""
    if IMAGE_SERVICE == "pollinations":
        return PollinationsAI()
    else:
        raise ValueError(f"不支持的图片服务: {IMAGE_SERVICE}")
