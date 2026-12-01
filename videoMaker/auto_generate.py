"""
完整的短视频自动生成流程
从故事文案到成品视频一键生成
"""

import argparse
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
from exceptions import ValidationError, ResumeError, ImageGenerationError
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
        total_steps = 5
        with tqdm(total=total_steps, desc="总进度", unit="步") as pbar:
            
            # 步骤1: 生成故事文案
            if resume_status.get("story"):
                print("\n【步骤 1/5】加载已有故事文案...")
                paths = get_project_paths(resume_dir)
                with open(paths['story'], 'r', encoding='utf-8') as f:
                    story = json.load(f)
                project_dir = resume_dir
            else:
                print("\n【步骤 1/5】生成故事文案...")
                story = generate_story(story_type, keywords)
                print(f"✅ 标题: {story['title']}")
                print(f"✅ 字数: {len(story['content'])} 字")
                
                project_dir = resume_dir or create_project_dir(story['title'])
                paths = get_project_paths(project_dir)
                
                with open(paths['story'], 'w', encoding='utf-8') as f:
                    json.dump(story, f, ensure_ascii=False, indent=2)
            
            pbar.update(1)
            
            # 步骤2: 生成语音（支持精确时间戳）
            timing_path = paths['audio'] + ".timing.json"
            if resume_status.get("audio"):
                print("\n【步骤 2/5】跳过语音生成（已存在）...")
            else:
                print("\n【步骤 2/5】生成语音...")
                tts_service = get_tts_service()
                with tqdm(total=1, desc="语音生成", leave=False) as sub_pbar:
                    produced = tts_service.generate_with_timestamps(story['content'], paths['audio'], voice)
                    if produced:
                        timing_path = produced
                    sub_pbar.update(1)

            pbar.update(1)
            
            # 步骤3: 并行生成图片
            if resume_status.get("images"):
                print("\n【步骤 3/5】跳过图片生成（已存在）...")
                images = [f"{paths['images_dir']}/scene_{i}.jpg" for i in range(1, num_images + 1)]
            else:
                print(f"\n【步骤 3/5】并行生成 {num_images} 张配图...")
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
                    raise ImageGenerationError("所有图片生成失败")
                
                print(f"✅ 成功生成 {len(images)} 张图片")
            
            pbar.update(1)
            
            # 步骤4: 生成字幕
            if resume_status.get("subtitle"):
                print("\n【步骤 4/5】跳过字幕生成（已存在）...")
            else:
                print("\n【步骤 4/5】生成字幕...")
                subtitle_gen = SubtitleGenerator()
                with tqdm(total=1, desc="字幕生成", leave=False) as sub_pbar:
                    subtitle_gen.generate(
                        story['content'],
                        paths['subtitle'],
                        audio_path=paths['audio'] if os.path.exists(paths['audio']) else None,
                        timing_path=timing_path if os.path.exists(timing_path) else None,
                    )
                    sub_pbar.update(1)
            
            pbar.update(1)
            
            # 步骤5: 合成视频
            if resume_status.get("video"):
                print("\n【步骤 5/5】跳过视频合成（已存在）...")
            else:
                print("\n【步骤 5/5】合成视频...")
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


def parse_cli_args(argv: List[str]) -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        prog="auto_generate.py",
        description="短视频自动生成工具",
    )
    parser.add_argument(
        "story_type",
        nargs="?",
        default=None,
        help=f"故事类型（可选值: {', '.join(STORY_TYPES)}）",
    )
    parser.add_argument(
        "voice",
        nargs="?",
        default="女声-温柔",
        help=f"语音类型（示例: {', '.join(VOICE_TYPES)}）",
    )
    parser.add_argument(
        "num_images",
        nargs="?",
        type=int,
        default=3,
        help=f"图片数量（{MIN_IMAGE_COUNT}-{MAX_IMAGE_COUNT}）",
    )
    parser.add_argument("--resume", help="断点续传目录")
    parser.add_argument(
        "--ffmpeg-subtitle",
        dest="use_ffmpeg_subtitle",
        action="store_const",
        const=True,
        default=None,
        help="使用 ffmpeg 烧录字幕（需安装 ffmpeg）",
    )
    parser.add_argument("--keywords", help="根据关键字生成故事（逗号分隔）")

    return parser.parse_args(argv)


def main():
    """主函数"""
    try:
        args = parse_cli_args(sys.argv[1:])
        generate_video(
            story_type=args.story_type,
            voice=args.voice,
            num_images=args.num_images,
            resume_dir=args.resume,
            use_ffmpeg_subtitle=args.use_ffmpeg_subtitle,
            keywords=args.keywords,
        )
        
    except ValidationError as e:
        print(f"\n❌ 参数错误: {e}")
        print("使用 --help 查看帮助")
        sys.exit(2)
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
