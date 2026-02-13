#!/usr/bin/env python3
"""
图片并行生成测试
"""

import os
import sys
import threading
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "videoMaker"))

from services.image import MultiAPIImageGenerator


class FakeQwenAPI:
    """模拟通义万相异步任务 API。"""

    def __init__(self):
        self.pending_tasks = {}
        self._tasks_lock = threading.Lock()

    def generate_image(self, prompt, output_path, max_retries=1):
        task_id = f"task-{abs(hash((prompt, output_path))) % 1000000}"
        with self._tasks_lock:
            self.pending_tasks[task_id] = (prompt, output_path, None)
        return task_id

    def wait_all_tasks(self, max_wait=120):
        results = {}
        with self._tasks_lock:
            items = list(self.pending_tasks.items())
            self.pending_tasks.clear()

        for task_id, (_, output_path, _) in items:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(b"fake-image-data")
            results[task_id] = output_path
        return results


class AlwaysFailAPI:
    """模拟始终失败的图片 API。"""

    def generate_image(self, prompt, output_path, max_retries=1):
        return None


def test_generate_images_parallel_qwen_async_keeps_order(tmp_path):
    generator = MultiAPIImageGenerator()
    fake_qwen = FakeQwenAPI()
    generator.apis = [("QwenWanx", fake_qwen)]

    output_dir = tmp_path / "images"
    prompts = ["场景一", "场景二", "场景三"]
    results = generator.generate_images_parallel(prompts, str(output_dir), max_workers=3)

    assert len(results) == 3
    assert results[0].endswith("scene_1.jpg")
    assert results[1].endswith("scene_2.jpg")
    assert results[2].endswith("scene_3.jpg")
    assert all(os.path.exists(path) for path in results)


def test_generate_images_parallel_fallback_to_backup(tmp_path):
    generator = MultiAPIImageGenerator()
    generator.apis = [("FailA", AlwaysFailAPI()), ("FailB", AlwaysFailAPI())]

    output_dir = tmp_path / "images"
    prompts = ["失败场景"]
    results = generator.generate_images_parallel(prompts, str(output_dir), max_workers=1)

    assert len(results) == 1
    assert results[0].endswith("scene_1.jpg")
    assert os.path.exists(results[0])
