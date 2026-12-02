#!/usr/bin/env python3
"""
自定义情感文案随拍视频入口（在原项目管线上接入自己的文案）。

与 run.py 的区别：run.py 只能用内置故事模板 / 关键字填充；
本脚本直接读取你自己写好的情感随拍文案（txt），复用同一套
TTS 配音 -> 配图 -> 字幕 -> 竖屏合成 管线出片。

用法示例：
    python3 custom_run.py --file input/文案.txt --title 慢慢才明白 --voice 女声-温柔 --num-images 3

文案文件约定：
    - 纯文本，每行 / 每句一段；空行可作为段落分隔
    - 15 秒口播建议 80-95 字；30 秒约 150-180 字
    - 结尾用一个软提问引导评论
"""

import argparse
import json
import os
import sys

# 让脚本能 import 到 videoMaker 包内模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "videoMaker"))

from services.tts import get_tts_service
from services.image import get_image_service
from services.subtitle import SubtitleGenerator
from services.video import VideoComposer
from utils import create_project_dir, get_project_paths
from logger import setup_logger

logger = setup_logger()


def read_text(file_path: str) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文案文件不存在: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read().strip()
    if not text:
        raise ValueError("文案文件为空")
    return text


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="用自定义情感文案生成随拍视频")
    p.add_argument("--file", default="input/文案.txt", help="文案 txt 路径")
    p.add_argument("--title", default="情感随拍", help="视频标题（用于项目目录名）")
    p.add_argument("--voice", default="女声-温柔", help="配音类型：女声-温柔 / 女声-亲切 / 男声-沉稳 / 男声-温和")
    p.add_argument("--num-images", type=int, default=3, help="配图数量 1-10")
    p.add_argument("--keywords", default="", help="配图关键词，逗号分隔")
    p.add_argument("--ffmpeg-subtitle", action="store_true", help="用 ffmpeg 烧录字幕（备选）")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    content = read_text(args.file)
    story = {
        "title": args.title,
        "content": content,
        "keywords": args.keywords or args.title,
    }

    print("=" * 60)
    print("🎬 自定义情感随拍视频")
    print("=" * 60)
    print(f"✅ 标题: {story['title']}")
    print(f"✅ 字数: {len(content)} 字")

    project_dir = create_project_dir(story["title"])
    paths = get_project_paths(project_dir)

    with open(paths["story"], "w", encoding="utf-8") as f:
        json.dump(story, f, ensure_ascii=False, indent=2)

    # 1. 配音（含逐句时间戳，用于字幕对齐）
    print("\n【1/4】生成语音...")
    tts = get_tts_service()
    timing_path = tts.generate_with_timestamps(content, paths["audio"], args.voice)

    # 2. 配图（多 API 自动降级，全失败时出文字封面兜底）
    print(f"\n【2/4】生成 {args.num_images} 张配图...")
    image_service = get_image_service()
    prompts = [
        f"{story['title']}, {story['keywords']}, handheld candid footage, warm evening light, film grain, emotional short video",
        f"{story['title']}, candid daily life, soft focus, Chinese emotional scene",
        f"{story['title']}, quiet night window, warm lighting, touching mood",
    ]
    for i in range(4, args.num_images + 1):
        prompts.append(f"{story['title']}, scene {i}, candid emotional moment")
    prompts = prompts[: args.num_images]
    images = image_service.generate_images_parallel(prompts, paths["images_dir"], max_workers=3)
    print(f"✅ 配图完成 {len(images)} 张")

    # 3. 字幕
    print("\n【3/4】生成字幕...")
    SubtitleGenerator().generate(
        content,
        paths["subtitle"],
        audio_path=paths["audio"] if os.path.exists(paths["audio"]) else None,
        timing_path=timing_path if timing_path and os.path.exists(timing_path) else None,
    )

    # 4. 合成竖屏成片
    print("\n【4/4】合成视频...")
    VideoComposer().compose(
        images,
        paths["audio"],
        paths["video"],
        paths["subtitle"],
        use_ffmpeg_subtitle=args.ffmpeg_subtitle,
    )

    print("\n" + "=" * 60)
    print("🎉 成片生成完成！")
    print("=" * 60)
    print(f"📁 项目目录: {project_dir}")
    print(f"📹 视频: {paths['video']}")
    print(f"🎵 音频: {paths['audio']}")
    print(f"📝 字幕: {paths['subtitle']}")
    print(f"📄 文案: {paths['story']}")


if __name__ == "__main__":
    main()
