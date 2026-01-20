"""
完整的短视频自动生成流程
从故事文案到成品视频一键生成
"""

import sys
import json
from main import generate_story
from services.tts import get_tts_service
from services.image import get_image_service
from services.subtitle import SubtitleGenerator
from services.video import VideoComposer
from utils import create_project_dir, get_project_paths


def generate_video(story_type=None, voice="女声-温柔", num_images=3):
    """一键生成短视频"""
    
    print("=" * 60)
    print("🎬 短视频自动生成系统")
    print("=" * 60)
    
    # 步骤1: 生成故事文案
    print("\n【步骤 1/6】生成故事文案...")
    story = generate_story(story_type)
    print(f"✅ 标题: {story['title']}")
    print(f"✅ 字数: {len(story['content'])} 字")
    
    # 步骤2: 创建项目目录
    print("\n【步骤 2/6】创建项目目录...")
    project_dir = create_project_dir(story['title'])
    paths = get_project_paths(project_dir)
    print(f"✅ 项目目录: {project_dir}")
    
    # 保存故事文案
    with open(paths['story'], 'w', encoding='utf-8') as f:
        json.dump(story, f, ensure_ascii=False, indent=2)
    
    # 步骤3: 生成语音
    print("\n【步骤 3/6】生成语音...")
    tts_service = get_tts_service()
    tts_service.text_to_speech(story['content'], paths['audio'], voice)
    
    # 步骤4: 生成图片
    print(f"\n【步骤 4/6】生成 {num_images} 张配图...")
    image_service = get_image_service()
    images = []
    
    keywords = story['keywords']
    prompts = [
        f"Chinese style illustration, {keywords}, opening scene, cinematic",
        f"Chinese emotional scene, {keywords.split(',')[0]}, dramatic moment",
        f"Chinese family scene, warm lighting, touching moment, high quality"
    ][:num_images]
    
    for i, prompt in enumerate(prompts, 1):
        print(f"生成第 {i}/{num_images} 张...")
        img_path = f"{paths['images_dir']}/scene_{i}.jpg"
        result = image_service.generate_image(prompt, img_path)
        
        if result:
            images.append(result)
        else:
            # 备用方案
            backup = image_service.generate_simple_cover(
                story['title'], 
                f"场景 {i}", 
                img_path
            )
            images.append(backup)
    
    # 步骤5: 生成字幕
    print("\n【步骤 5/6】生成字幕...")
    subtitle_gen = SubtitleGenerator()
    subtitle_gen.generate(story['content'], paths['subtitle'])
    
    # 步骤6: 合成视频
    print("\n【步骤 6/6】合成视频...")
    video_composer = VideoComposer()
    video_composer.compose(images, paths['audio'], paths['video'], paths['subtitle'])
    
    # 完成
    print("\n" + "=" * 60)
    print("🎉 视频生成完成！")
    print("=" * 60)
    print(f"📁 项目目录: {project_dir}")
    print(f"📹 视频文件: {paths['video']}")
    print(f"🎵 音频文件: {paths['audio']}")
    print(f"🖼️  图片数量: {len(images)} 张")
    print(f"📝 字幕文件: {paths['subtitle']}")
    print(f"📄 文案文件: {paths['story']}")
    print("=" * 60)
    
    return {
        "project_dir": project_dir,
        "story": story,
        "paths": paths,
        "images": images
    }


def main():
    """主函数"""
    story_type = sys.argv[1] if len(sys.argv) > 1 else None
    voice = sys.argv[2] if len(sys.argv) > 2 else "女声-温柔"
    num_images = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    
    if story_type == "--help":
        print("使用方法:")
        print("  python3 auto_generate.py [故事类型] [语音类型] [图片数量]")
        print("\n故事类型: 逆袭爽文, 温情感人, 悬疑反转, 邻里纠纷")
        print("语音类型: 女声-温柔, 女声-亲切, 男声-沉稳, 男声-温和")
        print("图片数量: 默认 3 张")
        print("\n示例:")
        print("  python3 auto_generate.py 悬疑反转 女声-温柔 3")
        return
    
    generate_video(story_type, voice, num_images)


if __name__ == "__main__":
    main()
