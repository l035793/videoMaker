"""
完整的短视频自动生成流程
从故事文案到成品视频一键生成
"""

import sys
import json
import os
from typing import Optional, Dict, List
from tqdm import tqdm
from story_generator import generate_story
from services.tts import get_tts_service
from services.image import get_image_service
from services.subtitle import SubtitleGenerator
from services.video import VideoComposer
from utils import create_project_dir, get_project_paths
from logger import setup_logger
from config import VIDEO_CONFIG, TTS_CONFIG, IMAGE_PARALLEL_WORKERS
from exceptions import ValidationError, ResumeError
from constants import STORY_TYPES, VOICE_TYPES, MIN_IMAGE_COUNT, MAX_IMAGE_COUNT

logger = setup_logger()


def validate_params(story_type: Optional[str], voice: str, num_images: int) -> None:
    """验证参数"""
    if story_type and story_type not in STORY_TYPES:
        raise ValidationError(f"无效的故事类型: {story_type}，可选: {', '.join(STORY_TYPES)}")
    
    valid_voices = set(VOICE_TYPES)
    valid_voices.update(TTS_CONFIG.get("edge", {}).get("voices", {}).keys())
    if voice not in valid_voices:
        raise ValidationError(f"无效的语音类型: {voice}，可选: {', '.join(sorted(valid_voices))}")
    
    if not isinstance(num_images, int) or num_images < MIN_IMAGE_COUNT or num_images > MAX_IMAGE_COUNT:
        raise ValidationError(f"图片数量必须在 {MIN_IMAGE_COUNT}-{MAX_IMAGE_COUNT} 之间，当前: {num_images}")


def check_resume(project_dir: str, expected_images: Optional[int] = None) -> Dict[str, bool]:
    """检查可恢复的步骤"""
    paths = get_project_paths(project_dir)
    if os.path.exists(paths['images_dir']):
        existing_images = [f for f in os.listdir(paths['images_dir']) if f.endswith('.jpg')]
    else:
        existing_images = []

    image_count = len(existing_images)

    if expected_images:
        expected_files = [f"scene_{i}.jpg" for i in range(1, expected_images + 1)]
        images_complete = all(
            os.path.exists(os.path.join(paths['images_dir'], name))
            for name in expected_files
        )
    else:
        images_complete = image_count > 0
    return {
        "story": os.path.exists(paths['story']),
        "audio": os.path.exists(paths['audio']),
        "images": images_complete,
        "images_count": image_count,
        "subtitle": os.path.exists(paths['subtitle']),
        "video": os.path.exists(paths['video'])
    }


def generate_video(story_type: Optional[str] = None, voice: str = "女声-温柔", 
                   num_images: int = 3, resume_dir: Optional[str] = None,
                   use_ffmpeg_subtitle: Optional[bool] = None, keywords: Optional[str] = None) -> Dict:
    """一键生成短视频"""
    
    try:
        validate_params(story_type, voice, num_images)
        
        print("=" * 60)
        print("🎬 短视频自动生成系统")
        print("=" * 60)
        logger.info(f"开始生成视频 - 类型: {story_type}, 语音: {voice}, 图片: {num_images}")
        
        # 断点续传检查
        resume_status = {}
        if resume_dir:
            if os.path.exists(resume_dir):
                resume_status = check_resume(resume_dir, expected_images=num_images)
                logger.info(f"检测到断点续传: {resume_dir}")
                print(f"\n⚠️  检测到未完成的项目: {resume_dir}")
                for step, completed in resume_status.items():
                    status = "✅" if completed else "❌"
                    if step == "images":
                        print(f"  {status} {step} ({resume_status.get('images_count', 0)}/{num_images})")
                    elif step == "images_count":
                        continue
                    else:
                        print(f"  {status} {step}")
            else:
                raise ResumeError(f"断点续传目录不存在: {resume_dir}")
        
        # 总进度条
        total_steps = 6
        with tqdm(total=total_steps, desc="总进度", unit="步") as pbar:
            
            # 步骤1: 生成故事文案
            if resume_status.get("story"):
                print("\n【步骤 1/6】加载已有故事文案...")
                paths = get_project_paths(resume_dir)
                with open(paths['story'], 'r', encoding='utf-8') as f:
                    story = json.load(f)
                project_dir = resume_dir
            else:
                print("\n【步骤 1/6】生成故事文案...")
                story = generate_story(story_type, keywords)
                print(f"✅ 标题: {story['title']}")
                print(f"✅ 字数: {len(story['content'])} 字")
                
                project_dir = resume_dir or create_project_dir(story['title'])
                paths = get_project_paths(project_dir)
                
                with open(paths['story'], 'w', encoding='utf-8') as f:
                    json.dump(story, f, ensure_ascii=False, indent=2)
            
            pbar.update(1)
            pbar.update(1)  # 完成
            
            # 步骤2: 生成语音
            if resume_status.get("audio"):
                print("\n【步骤 2/6】跳过语音生成（已存在）...")
            else:
                print("\n【步骤 2/6】生成语音...")
                tts_service = get_tts_service()
                with tqdm(total=1, desc="语音生成", leave=False) as sub_pbar:
                    tts_service.text_to_speech(story['content'], paths['audio'], voice)
                    sub_pbar.update(1)
            
            pbar.update(1)
            
            # 步骤3: 并行生成图片
            if resume_status.get("images"):
                print("\n【步骤 3/6】跳过图片生成（已存在）...")
                images = [f"{paths['images_dir']}/scene_{i}.jpg" for i in range(1, num_images + 1)]
            else:
                print(f"\n【步骤 3/6】并行生成 {num_images} 张配图...")
                image_service = get_image_service()
                
                # 使用故事标题和关键词生成更具体的 prompt
                title = story['title']
                keywords = story.get('keywords', '')
                
                # 生成包含故事特定信息的 prompt，避免不同故事使用相同素材
                primary_keyword = keywords.split(',')[0] if isinstance(keywords, str) and keywords else title
                base_prompts = [
                    f"{title}, {keywords}, opening scene, Chinese style illustration, cinematic",
                    f"{title}, {primary_keyword}, dramatic moment, Chinese emotional scene",
                    f"{title}, warm lighting, touching moment, Chinese family scene, high quality",
                ]
                prompts = base_prompts[:]
                for idx in range(len(base_prompts) + 1, num_images + 1):
                    prompts.append(
                        f"{title}, {keywords}, scene {idx}, Chinese style illustration, cinematic"
                    )
                prompts = prompts[:num_images]
                
                images = image_service.generate_images_parallel(
                    prompts,
                    paths['images_dir'],
                    max_workers=IMAGE_PARALLEL_WORKERS,
                )
                
                if not images:
                    raise RuntimeError("所有图片生成失败")
                
                print(f"✅ 成功生成 {len(images)} 张图片")
            
            pbar.update(1)
            
            # 步骤4: 生成字幕
            if resume_status.get("subtitle"):
                print("\n【步骤 4/6】跳过字幕生成（已存在）...")
            else:
                print("\n【步骤 4/6】生成字幕...")
                subtitle_gen = SubtitleGenerator()
                with tqdm(total=1, desc="字幕生成", leave=False) as sub_pbar:
                    subtitle_gen.generate(
                        story['content'],
                        paths['subtitle'],
                        audio_path=paths['audio'] if os.path.exists(paths['audio']) else None,
                    )
                    sub_pbar.update(1)
            
            pbar.update(1)
            
            # 步骤5: 合成视频
            if resume_status.get("video"):
                print("\n【步骤 5/6】跳过视频合成（已存在）...")
            else:
                print("\n【步骤 5/6】合成视频...")
                video_composer = VideoComposer()
                # 优先使用命令行参数，否则使用配置文件
                use_ffmpeg = use_ffmpeg_subtitle if use_ffmpeg_subtitle is not None else VIDEO_CONFIG.get("use_ffmpeg_subtitle", False)
                if use_ffmpeg:
                    logger.info("使用 ffmpeg 烧录字幕")
                video_composer.compose(images, paths['audio'], paths['video'], paths['subtitle'], use_ffmpeg)
            
            pbar.update(1)
        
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
        
        logger.info(f"视频生成成功: {paths['video']}")
        
        return {
            "project_dir": project_dir,
            "story": story,
            "paths": paths,
            "images": images
        }
        
    except Exception as e:
        logger.error(f"视频生成失败: {e}")
        print(f"\n❌ 错误: {e}")
        if 'project_dir' in locals():
            print(f"💡 提示: 可使用 --resume {project_dir} 继续生成")
        raise


def main():
    """主函数"""
    try:
        args = sys.argv[1:]
        
        # 解析参数
        story_type = None
        voice = "女声-温柔"
        num_images = 3
        resume_dir = None
        use_ffmpeg_subtitle = None
        keywords = None
        
        i = 0
        while i < len(args):
            if args[i] == "--help":
                print("使用方法:")
                print("  python3 auto_generate.py [故事类型] [语音类型] [图片数量]")
                print("  python3 auto_generate.py --resume <项目目录>")
                print("  python3 auto_generate.py [选项] --ffmpeg-subtitle")
                print("  python3 auto_generate.py [故事类型] --keywords <关键字>")
                print(f"\n故事类型: {', '.join(STORY_TYPES)}")
                print(f"语音类型: {', '.join(VOICE_TYPES)}")
                print("图片数量: 1-10，默认 3 张")
                print("\n选项:")
                print("  --resume <目录>      断点续传")
                print("  --ffmpeg-subtitle    使用 ffmpeg 烧录字幕（需安装 ffmpeg）")
                print("  --keywords <关键字>  根据关键字生成故事（逗号分隔）")
                print("\n示例:")
                print("  python3 auto_generate.py 悬疑反转 女声-温柔 3")
                print("  python3 auto_generate.py --resume output/20260121_123456_标题")
                print("  python3 auto_generate.py 逆袭爽文 --ffmpeg-subtitle")
                print("  python3 auto_generate.py 逆袭爽文 --keywords 婆婆,离婚,创业")
                print("  python3 auto_generate.py 邻里纠纷 --keywords 楼上,跳绳,音响")
                return
            elif args[i] == "--resume":
                if i + 1 >= len(args):
                    raise ValueError("--resume 需要提供目录路径")
                resume_dir = args[i + 1]
                i += 2
            elif args[i] == "--ffmpeg-subtitle":
                use_ffmpeg_subtitle = True
                i += 1
            elif args[i] == "--keywords":
                if i + 1 >= len(args):
                    raise ValueError("--keywords 需要提供关键字列表")
                keywords = args[i + 1]
                i += 2
            elif i == 0 and args[i] in STORY_TYPES:
                story_type = args[i]
                i += 1
            elif i == 1 and args[i] in VOICE_TYPES:
                voice = args[i]
                i += 1
            elif i == 2:
                num_images = int(args[i])
                i += 1
            else:
                raise ValueError(f"无法解析参数: {args[i]}")
        
        generate_video(story_type, voice, num_images, resume_dir, use_ffmpeg_subtitle, keywords)
        
    except ValueError as e:
        print(f"\n❌ 参数错误: {e}")
        print("使用 --help 查看帮助")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
        logger.info("用户中断生成")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 程序异常: {e}")
        logger.error(f"程序异常: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
