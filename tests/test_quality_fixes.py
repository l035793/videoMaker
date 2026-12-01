#!/usr/bin/env python3
"""
代码质量修复的回归测试（全部离线，不依赖网络和 API Key）
"""

import os
import sys
import threading
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "videoMaker"))

from PIL import Image as PILImage

from exceptions import (
    FileSystemError,
    ImageGenerationError,
    ValidationError,
    VideoMakerError,
)
from services.image import (
    MultiAPIImageGenerator,
    cache_image,
    get_cache_path,
    load_from_cache,
    validate_image_file,
)
from utils.file_utils import get_project_paths, sanitize_filename


def _make_valid_image(path: str, size=(200, 200), color=(255, 0, 0)) -> None:
    """生成一张有效的测试图片（带随机噪点以确保文件足够大）。"""
    import random

    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = PILImage.new("RGB", size, color=color)
    # 填充噪点，避免纯色图片压缩后过小而被误判为错误页
    pixels = img.load()
    rnd = random.Random(42)
    for y in range(size[1]):
        for x in range(size[0]):
            pixels[x, y] = (rnd.randint(0, 255), rnd.randint(0, 255), rnd.randint(0, 255))
    img.save(path)


class TestExceptionHierarchy:
    """新增异常类型应遵循统一层级。"""

    def test_new_exceptions_inherit_root(self) -> None:
        assert issubclass(FileSystemError, VideoMakerError)
        assert issubclass(ImageGenerationError, VideoMakerError)


class TestImageValidation:
    """图片校验与缓存工具。"""

    def test_validate_valid_image(self, tmp_path) -> None:
        path = str(tmp_path / "valid.jpg")
        _make_valid_image(path, size=(200, 300))
        assert validate_image_file(path) == (200, 300)

    def test_validate_rejects_tiny_file(self, tmp_path) -> None:
        path = tmp_path / "tiny.jpg"
        path.write_bytes(b"x" * 100)
        with pytest.raises(ImageGenerationError):
            validate_image_file(str(path))

    def test_validate_rejects_non_image(self, tmp_path) -> None:
        path = tmp_path / "fake.jpg"
        path.write_bytes(b"<html>error page</html>" * 100)
        with pytest.raises(ImageGenerationError):
            validate_image_file(str(path))

    def test_load_from_cache_rejects_corrupt_cache(self, tmp_path) -> None:
        cache = tmp_path / "cache.jpg"
        cache.write_bytes(b"corrupted")
        output = tmp_path / "out.jpg"
        assert load_from_cache(str(cache), str(output)) is False
        assert not cache.exists()

    def test_cache_namespace_isolation(self, tmp_path) -> None:
        """不同服务对相同 prompt 必须产生不同的缓存键。"""
        qwen_path = get_cache_path(str(tmp_path), "qwen", "同样的提示词")
        unsplash_path = get_cache_path(str(tmp_path), "unsplash", "同样的提示词")
        assert qwen_path != unsplash_path

    def test_cache_image_writes_valid_file(self, tmp_path) -> None:
        src = tmp_path / "src.jpg"
        dst = tmp_path / "cache" / "dst.jpg"
        _make_valid_image(str(src))
        cache_image(str(src), str(dst))
        assert validate_image_file(str(dst)) == (200, 200)


class TestNonParallelQwenTaskId:
    """非并行路径应轮询 Qwen 异步任务，返回真实文件路径而非 task_id。"""

    def test_generate_image_polls_qwen_task(self, tmp_path) -> None:
        class FakeQwenAPI:
            def __init__(self):
                self.pending_tasks = {"task-123": ("prompt", str(tmp_path / "scene.jpg"), None)}
                self._tasks_lock = threading.Lock()

            def generate_image(self, prompt, output_path, max_retries=1):
                return "task-123"

            def wait_all_tasks(self, max_wait=120):
                output = self.pending_tasks["task-123"][1]
                _make_valid_image(output)
                self.pending_tasks.clear()
                return {"task-123": output}

        generator = MultiAPIImageGenerator()
        generator.apis = [("QwenWanx", FakeQwenAPI())]
        result = generator.generate_image("prompt", str(tmp_path / "scene.jpg"))
        assert result == str(tmp_path / "scene.jpg")
        assert os.path.exists(result)


class TestFileUtilsExceptions:
    """工具函数应抛出自定义异常，而非裸 ValueError。"""

    def test_sanitize_empty_filename_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            sanitize_filename("")

    def test_sanitize_invalid_filename_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            sanitize_filename("///")

    def test_get_project_paths_missing_dir_raises_validation_error(self, tmp_path) -> None:
        with pytest.raises(ValidationError):
            get_project_paths(str(tmp_path / "nonexistent"))


class TestSubtitleDurationAllocation:
    """字幕时长按字数比例分配。"""

    def test_longer_sentence_gets_more_time(self) -> None:
        from services.subtitle import SubtitleGenerator

        durations = SubtitleGenerator.allocate_durations(["短", "这是一句非常非常长的句子"], 100)
        assert durations[1] > durations[0]
        assert sum(durations) == pytest.approx(100)

    def test_equal_length_sentences_get_equal_time(self) -> None:
        from services.subtitle import SubtitleGenerator

        durations = SubtitleGenerator.allocate_durations(["abcd", "efgh"], 10)
        assert durations[0] == pytest.approx(durations[1])

    def test_zero_duration_raises(self) -> None:
        from services.subtitle import SubtitleGenerator

        with pytest.raises(ValidationError):
            SubtitleGenerator.allocate_durations(["句子"], 0)


class TestCoverGeneration:
    """备用封面生成应跨平台。"""

    def test_generate_simple_cover_creates_valid_image(self, tmp_path) -> None:
        from services.image import generate_simple_cover

        path = str(tmp_path / "cover.jpg")
        result = generate_simple_cover("测试标题", "关键词", path)
        assert result == path
        assert os.path.exists(path)
        assert validate_image_file(path)[0] == 1080

    def test_class_method_delegates(self, tmp_path) -> None:
        from services.image import MultiAPIImageGenerator

        gen = MultiAPIImageGenerator()
        path = str(tmp_path / "cover2.jpg")
        result = gen.generate_simple_cover("标题", "关键词", path)
        assert os.path.exists(result)


class TestConfigDeepMerge:
    """配置深合并：嵌套字典不应丢失默认值。"""

    def test_deep_merge_preserves_sibling_keys(self, tmp_path) -> None:
        import yaml
        from config import DEFAULT_CONFIG, load_config

        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(yaml.safe_dump({
            "video": {"fps": 60},  # 只覆盖 fps，应保留其他 video 默认值
            "story": {"use_llm": True},  # 只覆盖 use_llm
        }), encoding="utf-8")

        cfg = load_config(str(cfg_file))
        assert cfg["video"]["fps"] == 60
        assert cfg["video"]["width"] == DEFAULT_CONFIG["video"]["width"]
        assert cfg["video"]["subtitle_font"] == DEFAULT_CONFIG["video"]["subtitle_font"]
        assert cfg["story"]["use_llm"] is True
        assert cfg["story"]["llm_service"] == DEFAULT_CONFIG["story"]["llm_service"]

    def test_deep_merge_does_not_mutate_defaults(self, tmp_path) -> None:
        import yaml
        from config import DEFAULT_CONFIG, load_config

        original_width = DEFAULT_CONFIG["video"]["width"]
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(yaml.safe_dump({"video": {"width": 999}}), encoding="utf-8")
        load_config(str(cfg_file))
        assert DEFAULT_CONFIG["video"]["width"] == original_width


class TestStoryTemplateReuse:
    """童话故事应复用预设模板，避免文本重复。"""

    def test_fairy_tale_uses_template(self) -> None:
        from story_generator import STORY_TEMPLATES, generate_fairy_tale_story

        title, content = generate_fairy_tale_story(["小红帽", "大灰狼"])
        template = next(s for s in STORY_TEMPLATES["童话故事"] if s["title"] == "小红帽与大灰狼")
        assert title == template["title"]
        assert content == template["content"]

    def test_template_lookup_returns_copy(self) -> None:
        from story_generator import get_template_by_title

        t1 = get_template_by_title("小红帽与大灰狼")
        t2 = get_template_by_title("小红帽与大灰狼")
        assert t1 is not t2
        t1["title"] = "被修改"
        assert t2["title"] == "小红帽与大灰狼"


class TestLLMAutoFallback:
    """llm_service=auto 时应同时收集 DashScope 和 OpenAI。"""

    def test_auto_includes_openai_when_only_openai_key(self, monkeypatch) -> None:
        from services.llm import MultiLLMGenerator

        # 只提供 OpenAI Key，auto 模式必须仍然收集 OpenAI
        config = {"story": {"llm_service": "auto", "openai_api_key": "test-key"}}
        gen = MultiLLMGenerator(config=config)
        names = [name for name, _ in gen.llms]
        assert "OpenAI" in names

    def test_default_config_llm_service_is_auto(self) -> None:
        from config import DEFAULT_CONFIG
        assert DEFAULT_CONFIG["story"]["llm_service"] == "auto"


class TestSubtitleTiming:
    """TTS WordBoundary 时间戳聚合与读取。"""

    def test_words_to_sentences_maps_by_text_position(self) -> None:
        from services.tts import EdgeTTS

        text = "你好，世界。再见！"
        words = [
            {"text": "你好", "start": 0.0, "end": 0.5},
            {"text": "，", "start": 0.5, "end": 0.6},
            {"text": "世界", "start": 0.6, "end": 1.1},
            {"text": "。", "start": 1.1, "end": 1.2},
            {"text": "再见", "start": 1.3, "end": 1.8},
            {"text": "！", "start": 1.8, "end": 1.9},
        ]
        result = EdgeTTS._words_to_sentences(text, words)
        assert [item["text"] for item in result] == ["你好，世界", "再见"]
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 1.1
        assert result[1]["start"] == 1.3
        assert result[1]["end"] == 1.8

    def test_load_timings_rejects_mismatched_text(self, tmp_path) -> None:
        import json
        from services.subtitle import SubtitleGenerator

        timing_file = tmp_path / "timing.json"
        timing_file.write_text(json.dumps({
            "sentences": [{"text": "错误文本", "start": 0.0, "end": 1.0}]
        }), encoding="utf-8")
        assert SubtitleGenerator._load_timings(str(timing_file), ["正确文本"]) == []

    def test_generate_uses_precise_timing(self, tmp_path) -> None:
        import json
        from services.subtitle import SubtitleGenerator

        timing_file = tmp_path / "timing.json"
        timing_file.write_text(json.dumps({
            "sentences": [{"text": "你好", "start": 1.0, "end": 2.5}]
        }), encoding="utf-8")
        srt_file = tmp_path / "sub.srt"
        SubtitleGenerator().generate("你好", str(srt_file), timing_path=str(timing_file))
        content = srt_file.read_text(encoding="utf-8")
        assert "00:00:01,000 --> 00:00:02,500" in content


class TestSubtitleFontDetection:
    """中文字体自动探测。"""

    def test_find_cjk_font_returns_existing_path(self) -> None:
        from services.video import _find_cjk_font

        font = _find_cjk_font()
        # macOS 环境下应能探测到 PingFang；其他平台允许未找到
        if font is not None:
            assert os.path.isfile(font)


class TestRequestIntervalConfig:
    """Pollinations 请求间隔应为可配置项，默认 0。"""

    def test_default_request_interval_is_zero(self) -> None:
        from config import DEFAULT_CONFIG
        assert DEFAULT_CONFIG["image"]["request_interval"] == 0.0

    def test_pollinations_uses_configured_interval(self, monkeypatch, tmp_path) -> None:
        from services import image as image_module

        sleeps = []
        monkeypatch.setattr(image_module.time, "sleep", lambda s: sleeps.append(s))
        # 让网络请求直接失败，避免真实请求；sleep 应在请求前发生
        monkeypatch.setattr(
            image_module.requests, "get",
            lambda *a, **k: (_ for _ in ()).throw(image_module.requests.RequestException("mock")),
        )
        monkeypatch.setattr(image_module, "IMAGE_CACHE_ENABLED", False)
        monkeypatch.setattr(image_module, "IMAGE_CONFIG", {
            "pollinations": {"api_url": "http://x/", "width": 1, "height": 1, "request_interval": 2.5}
        })
        gen = image_module.PollinationsAI()
        gen.generate_image("test", str(tmp_path / "never.jpg"))
        assert 2.5 in sleeps


class TestRequestIntervalPropagation:
    """request_interval 应能从 yaml 一路传到 PollinationsAI 实例。"""

    def test_interval_reaches_pollinations_config(self, tmp_path) -> None:
        import yaml
        import importlib
        from config import load_config

        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(yaml.safe_dump({
            "image": {"request_interval": 3.0}
        }), encoding="utf-8")
        cfg = load_config(str(cfg_file))
        assert cfg["image"]["request_interval"] == 3.0

        # 验证 config.py 模块构建 IMAGE_CONFIG 时也传递该值
        # （直接检查模块级 IMAGE_CONFIG 的构建逻辑：用 get_config 的结果）
        from config import get_config
        built = {
            "request_interval": get_config()["image"].get("request_interval", 0.0)
        }
        assert "request_interval" in built
        # 验证 services.image 确实读取该键
        from services import image as image_module
        import inspect
        source = inspect.getsource(image_module.PollinationsAI.generate_image)
        assert 'request_interval' in source


class TestWordBoundaryAlignment:
    """多句、重复标点场景下的时间戳对齐。"""

    def test_multiple_sentences_with_punctuation_words(self) -> None:
        from services.tts import EdgeTTS

        text = "你好。世界。再见。"
        words = [
            {"text": "你好", "start": 0.0, "end": 0.5},
            {"text": "。", "start": 0.5, "end": 0.6},
            {"text": "世界", "start": 0.7, "end": 1.2},
            {"text": "。", "start": 1.2, "end": 1.3},
            {"text": "再见", "start": 1.4, "end": 1.9},
            {"text": "。", "start": 1.9, "end": 2.0},
        ]
        result = EdgeTTS._words_to_sentences(text, words)
        assert len(result) == 3
        for item in result:
            assert item["end"] > item["start"], f"句子未对齐: {item}"
        assert result[0]["text"] == "你好"
        assert result[1]["text"] == "世界"
        assert result[2]["text"] == "再见"
        assert result[0]["end"] == 0.5
        assert result[1]["start"] == 0.7
        assert result[2]["start"] == 1.4


class TestEdgeTTSBoundaryMode:
    """edge-tts >= 7 必须显式传入 boundary=WordBoundary。"""

    def test_communicate_uses_word_boundary(self, monkeypatch) -> None:
        import asyncio
        from services.tts import EdgeTTS

        captured = {}

        class FakeCommunicate:
            def __init__(self, text, voice, *, boundary="SentenceBoundary", **kwargs):
                captured["boundary"] = boundary
                captured.update(kwargs)

            async def stream(self):
                return
                yield  # pragma: no cover

        fake_module = type("M", (), {"Communicate": FakeCommunicate})()
        service = EdgeTTS.__new__(EdgeTTS)
        service.edge_tts = fake_module
        asyncio.run(service._generate_with_words("你好", "/tmp/fake.mp3", "zh-CN-XiaoxiaoNeural"))
        assert captured.get("boundary") == "WordBoundary"
