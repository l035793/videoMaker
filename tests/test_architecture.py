#!/usr/bin/env python3
"""
基础架构测试
"""

import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "videoMaker"))

from auto_generate import parse_cli_args, validate_params
from constants import (
    DEFAULT_PARALLEL_WORKERS,
    IMAGE_HEIGHT,
    IMAGE_WIDTH,
    STORY_TYPES,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    VOICE_TYPES,
)
from exceptions import ConfigError, ValidationError, VideoMakerError
from models import ImageConfig, Scene, Story, TTSConfig, VideoConfig


def test_exception_hierarchy() -> None:
    """异常类型继承关系应正确。"""
    assert issubclass(ConfigError, VideoMakerError)
    assert issubclass(ValidationError, VideoMakerError)


def test_constants_basic_ranges() -> None:
    """关键常量应满足基本约束。"""
    assert STORY_TYPES
    assert VOICE_TYPES
    assert IMAGE_WIDTH > 0 and IMAGE_HEIGHT > 0
    assert VIDEO_WIDTH > 0 and VIDEO_HEIGHT > 0
    assert DEFAULT_PARALLEL_WORKERS >= 1


def test_story_model_roundtrip() -> None:
    """故事模型应能正确序列化和反序列化。"""
    scene = Scene(description="一个温馨的家庭场景", image_prompt="warm family scene")
    story = Story(title="测试故事", scenes=[scene])
    payload = story.to_dict()
    rebuilt = Story.from_dict(payload)

    assert rebuilt.title == "测试故事"
    assert len(rebuilt.scenes) == 1
    assert rebuilt.scenes[0].description == "一个温馨的家庭场景"


def test_config_models_defaults() -> None:
    """配置模型默认值应稳定。"""
    tts_config = TTSConfig()
    image_config = ImageConfig()
    video_config = VideoConfig()

    assert tts_config.service == "edge"
    assert image_config.width == 1080
    assert image_config.height == 1920
    assert video_config.fps == 30


def test_validate_params_success() -> None:
    """合法参数应通过校验。"""
    validate_params("逆袭爽文", "女声-温柔", 3)


def test_validate_params_invalid_story_type() -> None:
    with pytest.raises(ValidationError):
        validate_params("无效类型", "女声-温柔", 3)


def test_validate_params_invalid_voice() -> None:
    with pytest.raises(ValidationError):
        validate_params("逆袭爽文", "无效语音", 3)


def test_validate_params_invalid_image_count() -> None:
    with pytest.raises(ValidationError):
        validate_params("逆袭爽文", "女声-温柔", 20)


def test_parse_cli_args_defaults() -> None:
    args = parse_cli_args([])
    assert args.story_type is None
    assert args.voice == "女声-温柔"
    assert args.num_images == 3
    assert args.resume is None
    assert args.use_ffmpeg_subtitle is None
    assert args.keywords is None


def test_parse_cli_args_full() -> None:
    args = parse_cli_args(
        ["逆袭爽文", "女声-亲切", "5", "--keywords", "婆婆,离婚,创业", "--ffmpeg-subtitle"]
    )
    assert args.story_type == "逆袭爽文"
    assert args.voice == "女声-亲切"
    assert args.num_images == 5
    assert args.keywords == "婆婆,离婚,创业"
    assert args.use_ffmpeg_subtitle is True


def test_parse_cli_args_resume_only() -> None:
    args = parse_cli_args(["--resume", os.path.join("output", "example_project")])
    assert args.resume.endswith("example_project")
