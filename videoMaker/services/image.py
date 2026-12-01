"""
图片生成服务接口 - 支持多个免费 API 自动降级
"""

import requests
import os
import time
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from abc import ABC, abstractmethod
from PIL import Image as PILImage, ImageDraw, ImageFont
from config import IMAGE_SERVICE, IMAGE_CONFIG, IMAGE_CACHE_DIR, IMAGE_CACHE_ENABLED
from logger import setup_logger
from exceptions import ImageGenerationError, ValidationError
from constants import MAX_RETRIES, RETRY_DELAY, DEFAULT_PARALLEL_WORKERS

logger = setup_logger()


def validate_image_file(path: str, min_bytes: int = 1000) -> tuple:
    """
    校验图片文件是否真实有效，返回 (width, height)。

    Args:
        path: 待校验的图片路径
        min_bytes: 最小文件字节数，过滤空白/错误页

    Returns:
        图片尺寸 (width, height)

    Raises:
        ImageGenerationError: 文件过小、格式无效或无法读取
    """
    if not os.path.exists(path):
        raise ImageGenerationError(f"图片文件不存在: {path}")

    file_size = os.path.getsize(path)
    if file_size < min_bytes:
        raise ImageGenerationError(f"图片文件过小 ({file_size} bytes)，可能是空白图片或错误页")

    try:
        with PILImage.open(path) as img:
            img_size = img.size
            img.verify()
        return img_size
    except Exception as exc:
        raise ImageGenerationError(f"图片格式无效: {exc}")


def cache_image(source_path: str, cache_path: str) -> None:
    """
    将已校验的图片写入缓存（原子写入，避免并发写坏缓存）。

    Args:
        source_path: 源图片路径
        cache_path: 缓存目标路径
    """
    import shutil

    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    tmp_path = f"{cache_path}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        shutil.copy(source_path, tmp_path)
        os.replace(tmp_path, cache_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def get_cache_path(cache_dir: str, namespace: str, prompt: str) -> str:
    """
    生成带服务命名空间的缓存路径，避免不同 API 共用同一缓存键。

    Args:
        cache_dir: 缓存根目录
        namespace: 服务命名空间（如 qwen、unsplash）
        prompt: 图片提示词

    Returns:
        缓存文件路径
    """
    key = hashlib.md5(f"{namespace}:{prompt}".encode("utf-8")).hexdigest()
    return os.path.join(cache_dir, f"{namespace}_{key}.jpg")


def load_from_cache(cache_path: str, output_path: str) -> bool:
    """
    从缓存加载图片；缓存文件损坏时删除并返回 False。

    Args:
        cache_path: 缓存文件路径
        output_path: 输出文件路径

    Returns:
        是否成功从缓存加载
    """
    import shutil

    if not os.path.exists(cache_path):
        return False
    try:
        validate_image_file(cache_path)
    except ImageGenerationError:
        logger.warning(f"⚠️ 缓存图片损坏，已删除: {cache_path}")
        os.remove(cache_path)
        return False
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy(cache_path, output_path)
    return True


def _load_cjk_font(size: int):
    """
    跨平台加载可渲染中文的字体，找不到时回退默认字体。

    Args:
        size: 字号

    Returns:
        PIL ImageFont 实例
    """
    # 常见平台的中文字体路径（按优先级排列）
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",       # macOS
        "/System/Library/Fonts/STHeiti Light.ttc",  # macOS 备选
        "C:/Windows/Fonts/msyh.ttc",                # Windows 微软雅黑
        "C:/Windows/Fonts/simhei.ttf",              # Windows 黑体
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",  # Linux 文泉驿
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",  # Linux Noto
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    logger.warning("⚠️ 未找到中文字体，备用封面可能无法正常显示中文")
    return ImageFont.load_default()


def generate_simple_cover(title: str, keywords: str, output_path: str,
                          width: int = 1080, height: int = 1920) -> str:
    """
    生成纯文字备用封面（所有 API 失败时的保底方案）。

    Args:
        title: 封面标题
        keywords: 封面副标题/关键词
        output_path: 输出路径
        width: 画布宽度
        height: 画布高度

    Returns:
        生成的图片路径

    Raises:
        ImageGenerationError: 备用封面生成失败
    """
    try:
        logger.info(f"生成备用文字封面: {title}")
        img = PILImage.new("RGB", (width, height), color=(50, 50, 80))
        draw = ImageDraw.Draw(img)

        font_title = _load_cjk_font(80)
        font_keywords = _load_cjk_font(40)

        title_bbox = draw.textbbox((0, 0), title, font=font_title)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        draw.text((title_x, height // 2 - 160), title, fill=(255, 255, 255), font=font_title)

        keywords_bbox = draw.textbbox((0, 0), keywords, font=font_keywords)
        keywords_width = keywords_bbox[2] - keywords_bbox[0]
        keywords_x = (width - keywords_width) // 2
        draw.text((keywords_x, height // 2 + 40), keywords, fill=(200, 200, 200), font=font_keywords)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        img.save(output_path)
        logger.info(f"✅ 备用封面生成成功: {output_path}")
        return output_path
    except Exception as e:
        logger.error(f"❌ 备用封面生成失败: {e}")
        raise ImageGenerationError(f"备用封面生成失败: {e}")


class ImageGeneratorBase(ABC):
    """图片生成服务基类"""
    
    @abstractmethod
    def generate_image(self, prompt, output_path):
        """生成单张图片"""
        pass


class QwenWanxAPI(ImageGeneratorBase):
    """通义万相图片生成 API"""
    
    def __init__(self, api_key=None):
        # 从配置或环境变量获取 API Key
        if api_key is None:
            try:
                from config import get_config
                config = get_config()
                api_key = config.get('story', {}).get('qwen_api_key')
            except Exception as exc:
                logger.warning(f"加载通义万相配置失败，将回退到环境变量: {exc}")
        
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY")
        self.api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
        self.pending_tasks = {}  # 存储待处理任务 {task_id: (prompt, output_path, cache_path)}
        self._tasks_lock = threading.Lock()
    
    def _get_cache_path(self, prompt):
        """获取缓存路径（按服务命名空间隔离）"""
        return get_cache_path(self.cache_dir, "qwen", prompt)

    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        if not self.api_key:
            logger.warning("⚠️  未配置通义千问 API Key，跳过万相图片生成")
            return None

        # 检查缓存（校验缓存文件有效性）
        cache_path = self._get_cache_path(prompt)
        if self.cache_enabled and load_from_cache(cache_path, output_path):
            logger.info(f"✅ 使用缓存图片: {prompt[:50]}...")
            return output_path

        logger.info(f"通义万相提交任务: {prompt[:50]}...")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable"
        }
        
        data = {
            "model": "wanx-v1",
            "input": {
                "prompt": prompt
            },
            "parameters": {
                "size": "1024*1024"
            }
        }
        
        try:
            # 提交异步任务
            response = requests.post(self.api_url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            # 获取任务 ID
            task_id = result.get("output", {}).get("task_id")
            if not task_id:
                raise ImageGenerationError(f"未获取到任务 ID: {result}")
            
            logger.info(f"✅ 任务已提交: {task_id[:8]}...")
            
            # 保存任务信息，稍后统一轮询
            with self._tasks_lock:
                self.pending_tasks[task_id] = (prompt, output_path, cache_path)
            
            # 返回 task_id 作为占位符
            return task_id
            
        except Exception as e:
            logger.warning(f"⚠️  通义万相提交失败: {e}")
            return None
    
    def wait_all_tasks(self, max_wait=120):
        """统一轮询所有待处理任务"""
        with self._tasks_lock:
            has_tasks = bool(self.pending_tasks)
        if not has_tasks:
            return {}
        
        logger.info(f"🔄 开始轮询 {len(self.pending_tasks)} 个任务...")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        results = {}
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            with self._tasks_lock:
                if not self.pending_tasks:
                    break
                tasks_snapshot = list(self.pending_tasks.items())
            completed_tasks = []
            
            for task_id, (prompt, output_path, cache_path) in tasks_snapshot:
                try:
                    query_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
                    response = requests.get(query_url, headers=headers, timeout=10)
                    response.raise_for_status()
                    result = response.json()
                    
                    status = result.get("output", {}).get("task_status")
                    
                    if status == "SUCCEEDED":
                        image_url = result["output"]["results"][0]["url"]
                        
                        # 下载图片
                        img_response = requests.get(image_url, timeout=30)
                        img_response.raise_for_status()
                        
                        os.makedirs(os.path.dirname(output_path), exist_ok=True)
                        with open(output_path, 'wb') as f:
                            f.write(img_response.content)
                        
                        # 验证并缓存
                        validate_image_file(output_path)
                        if self.cache_enabled:
                            cache_image(output_path, cache_path)
                        
                        logger.info(f"✅ 任务完成: {task_id[:8]}... -> {output_path}")
                        results[task_id] = output_path
                        completed_tasks.append(task_id)
                        
                    elif status == "FAILED":
                        error_msg = result.get("output", {}).get("message", "未知错误")
                        logger.warning(f"❌ 任务失败: {task_id[:8]}... - {error_msg}")
                        results[task_id] = None
                        completed_tasks.append(task_id)
                        
                except Exception as e:
                    logger.warning(f"⚠️  查询任务 {task_id[:8]}... 失败: {e}")
            
            # 移除已完成的任务
            with self._tasks_lock:
                for task_id in completed_tasks:
                    if task_id in self.pending_tasks:
                        del self.pending_tasks[task_id]
            
            with self._tasks_lock:
                has_pending = bool(self.pending_tasks)
            if has_pending:
                time.sleep(3)
        
        # 超时的任务
        with self._tasks_lock:
            timeout_tasks = list(self.pending_tasks.keys())
        for task_id in timeout_tasks:
            logger.warning(f"⚠️  任务超时: {task_id[:8]}...")
            results[task_id] = None
        
        with self._tasks_lock:
            self.pending_tasks.clear()
        return results


class PollinationsAI(ImageGeneratorBase):
    """Pollinations AI 实现"""
    
    # Pollinations 超限图片特征（根据实际观察）
    RATE_LIMIT_INDICATORS = {
        'min_size': 130000,  # 超限图片通常在 130-140KB
        'max_size': 145000,
        'dimensions': [(576, 1024)]  # 常见的超限图片尺寸
    }
    
    def __init__(self):
        self.config = IMAGE_CONFIG["pollinations"]
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _get_cache_path(self, prompt):
        """获取缓存路径（按服务命名空间隔离）"""
        return get_cache_path(self.cache_dir, "pollinations", prompt)

    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        if not prompt or not prompt.strip():
            raise ValidationError("提示词不能为空")

        if not output_path:
            raise ValidationError("输出路径不能为空")

        # 检查缓存（校验缓存文件有效性）
        cache_path = self._get_cache_path(prompt)
        if self.cache_enabled and load_from_cache(cache_path, output_path):
            logger.info(f"✅ 使用缓存图片: {prompt[:50]}...")
            return output_path

        url = f"{self.config['api_url']}{requests.utils.quote(prompt)}"
        params = {
            "width": self.config["width"],
            "height": self.config["height"],
            "nologo": "true"
        }
        
        logger.info(f"开始生成图片: {prompt[:50]}...")

        # 可选请求间隔：默认 0，不再无条件固定等待 1.5 秒
        request_interval = float(self.config.get("request_interval", 0.0) or 0.0)
        if request_interval > 0:
            time.sleep(request_interval)

        for attempt in range(max_retries):
            try:
                response = requests.get(url, params=params, timeout=30)
                response.raise_for_status()
                
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                img_size = validate_image_file(output_path)
                file_size = os.path.getsize(output_path)
                logger.info(f"✅ 图片验证通过: {img_size}, {file_size} bytes")

                # 检测超限图片特征
                if self._is_rate_limit_image(file_size, img_size):
                    logger.error(f"❌ Pollinations 检测到超限图片特征: 大小={file_size}, 尺寸={img_size}")
                    logger.warning("⚠️  Pollinations 已达到免费额度限制，停止使用此 API")
                    raise ImageGenerationError("检测到超限图片，Pollinations 已达限制")

                # 保存到缓存（仅缓存已校验的图片）
                if self.cache_enabled:
                    cache_image(output_path, cache_path)
                    logger.info("💾 图片已缓存")
                
                logger.info(f"✅ Pollinations 图片生成成功")
                return output_path
                
            except requests.RequestException as e:
                logger.warning(f"⚠️  Pollinations 第 {attempt + 1} 次请求失败: {e}")
                if attempt < max_retries - 1:
                    time.sleep(RETRY_DELAY)
                else:
                    logger.error(f"❌ Pollinations 可能已超限或网络问题")
            except ImageGenerationError as e:
                logger.error(f"❌ Pollinations {e}")
                break  # 不重试，直接返回 None 让系统切换 API
            except Exception as e:
                logger.error(f"❌ Pollinations 图片生成异常: {e}")
                if attempt == max_retries - 1:
                    break
        
        logger.warning("⚠️  Pollinations 所有尝试均失败")
        return None
    
    def _is_rate_limit_image(self, file_size: int, img_size: tuple) -> bool:
        """
        检测是否是超限图片
        
        Args:
            file_size: 文件大小（bytes）
            img_size: 图片尺寸 (width, height)
            
        Returns:
            True 如果是超限图片
        """
        # 检查文件大小是否在超限范围内
        size_match = (self.RATE_LIMIT_INDICATORS['min_size'] <= file_size <= 
                     self.RATE_LIMIT_INDICATORS['max_size'])
        
        # 检查尺寸是否匹配
        dimension_match = img_size in self.RATE_LIMIT_INDICATORS['dimensions']
        
        return size_match and dimension_match
    
    def generate_images_parallel(self, prompts, output_dir, max_workers=DEFAULT_PARALLEL_WORKERS):
        """并行生成多张图片"""
        logger.info(f"并行生成 {len(prompts)} 张图片，线程数: {max_workers}")
        
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}
            for i, prompt in enumerate(prompts, 1):
                output_path = os.path.join(output_dir, f"scene_{i}.jpg")
                future = executor.submit(self.generate_image, prompt, output_path)
                futures[future] = (i, prompt, output_path)
            
            for future in as_completed(futures):
                i, prompt, output_path = futures[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                        logger.info(f"✅ 图片 {i}/{len(prompts)} 完成")
                    else:
                        logger.warning(f"⚠️  图片 {i} 生成失败，使用备用方案")
                        backup = self.generate_simple_cover(f"场景 {i}", f"场景 {i}", output_path)
                        results.append(backup)
                except Exception as e:
                    logger.error(f"❌ 图片 {i} 异常: {e}")
                    backup = self.generate_simple_cover(f"场景 {i}", f"场景 {i}", output_path)
                    results.append(backup)
        
        return results
    
    def generate_simple_cover(self, title, keywords, output_path):
        """生成简单文字封面（备用），委托给公共实现。"""
        return generate_simple_cover(title, keywords, output_path)


class CraiyonAI(ImageGeneratorBase):
    """Craiyon (DALL-E Mini) 实现 - 完全免费"""
    
    def __init__(self):
        self.api_url = "https://api.craiyon.com/v3"
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _get_cache_path(self, prompt):
        """获取缓存路径（按服务命名空间隔离）"""
        return get_cache_path(self.cache_dir, "craiyon", prompt)

    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        if not prompt or not prompt.strip():
            raise ValidationError("提示词不能为空")

        # 检查缓存（校验缓存文件有效性）
        cache_path = self._get_cache_path(prompt)
        if self.cache_enabled and load_from_cache(cache_path, output_path):
            logger.info(f"使用缓存图片: {prompt[:50]}...")
            return output_path

        logger.info(f"Craiyon 生成图片: {prompt[:50]}...")
        
        try:
            # Craiyon API 请求
            response = requests.post(
                self.api_url,
                json={"prompt": prompt},
                timeout=60  # Craiyon 比较慢
            )
            response.raise_for_status()
            data = response.json()
            
            # 获取第一张图片
            if data.get("images") and len(data["images"]) > 0:
                import base64
                img_data = base64.b64decode(data["images"][0])
                
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(img_data)

                # 校验后再缓存
                validate_image_file(output_path)
                if self.cache_enabled:
                    cache_image(output_path, cache_path)

                logger.info("✅ Craiyon 图片生成成功")
                return output_path
            else:
                logger.error("❌ Craiyon 返回数据为空")
                raise ImageGenerationError("Craiyon 返回数据为空")
                
        except Exception as e:
            logger.error(f"❌ Craiyon 生成失败: {e}")
            return None


class UnsplashAPI(ImageGeneratorBase):
    """Unsplash 真实图片 API"""
    
    def __init__(self):
        # Unsplash 公开 API，无需 key 也能用（有限制）
        self.api_url = "https://source.unsplash.com/1080x1920"
        self.search_url = "https://api.unsplash.com/search/photos"
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _get_cache_path(self, prompt):
        """获取缓存路径（按服务命名空间隔离）"""
        return get_cache_path(self.cache_dir, "unsplash", prompt)

    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        if not prompt or not prompt.strip():
            raise ValidationError("提示词不能为空")

        # 检查缓存（校验缓存文件有效性）
        cache_path = self._get_cache_path(prompt)
        if self.cache_enabled and load_from_cache(cache_path, output_path):
            logger.info(f"使用缓存图片: {prompt[:50]}...")
            return output_path

        logger.info(f"Unsplash 获取图片: {prompt[:50]}...")
        
        try:
            # 使用 Source API（无需 key）
            # 提取关键词
            keywords = prompt.split(',')[0].strip()
            url = f"{self.api_url}/?{keywords}"
            
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(response.content)

            # 校验后再缓存（source.unsplash.com 可能返回错误页）
            validate_image_file(output_path)
            if self.cache_enabled:
                cache_image(output_path, cache_path)

            logger.info("✅ Unsplash 图片获取成功")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Unsplash 获取失败: {e}")
            return None


class HuggingFaceAPI(ImageGeneratorBase):
    """Hugging Face Stable Diffusion API"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("HUGGINGFACE_API_KEY")
        # 使用 CompVis 的原始模型
        self.api_url = "https://api-inference.huggingface.co/models/CompVis/stable-diffusion-v1-4"
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
        
        if not self.api_key:
            logger.warning("未设置 Hugging Face API Key，将跳过此 API")
    
    def _get_cache_path(self, prompt):
        """获取缓存路径（按服务命名空间隔离）"""
        return get_cache_path(self.cache_dir, "huggingface", prompt)

    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        if not self.api_key:
            return None

        if not prompt or not prompt.strip():
            raise ValidationError("提示词不能为空")

        # 检查缓存（校验缓存文件有效性）
        cache_path = self._get_cache_path(prompt)
        if self.cache_enabled and load_from_cache(cache_path, output_path):
            logger.info(f"使用缓存图片: {prompt[:50]}...")
            return output_path

        logger.info(f"Hugging Face 生成图片: {prompt[:50]}...")
        
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            payload = {"inputs": prompt}
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(response.content)

            # 校验后再缓存
            validate_image_file(output_path)
            if self.cache_enabled:
                cache_image(output_path, cache_path)

            logger.info("✅ Hugging Face 图片生成成功")
            return output_path
            
        except Exception as e:
            logger.warning(f"⚠️  Hugging Face 生成失败: {e}")
            return None


class MultiAPIImageGenerator(ImageGeneratorBase):
    """多 API 自动降级图片生成器"""
    
    def __init__(self):
        self.apis = [
            ("QwenWanx", QwenWanxAPI()),      # 首选：通义万相，稳定且有免费额度
            ("Unsplash", UnsplashAPI()),      # 备用：真实图片，快速
            ("Craiyon", CraiyonAI()),         # 备用：AI 生成，慢但稳定
            ("Pollinations", PollinationsAI()),  # 最后：可能超限
        ]
        self.cache_dir = IMAGE_CACHE_DIR
        self.cache_enabled = IMAGE_CACHE_ENABLED
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def generate_image(self, prompt, output_path, max_retries=MAX_RETRIES):
        """尝试所有 API，直到成功"""
        if not prompt or not prompt.strip():
            raise ValidationError("提示词不能为空")
        
        logger.info(f"🎨 开始生成图片: {prompt[:50]}...")
        
        # 依次尝试每个 API
        for api_name, api in self.apis:
            try:
                logger.info(f"📡 尝试使用 {api_name} API...")
                result = api.generate_image(prompt, output_path, max_retries=1)
                if result:
                    # QwenWanx 返回的是异步 task_id，需轮询后才能拿到真实路径
                    if api_name == "QwenWanx" and isinstance(result, str) and not os.path.exists(result):
                        logger.info("⏳ 通义万相异步任务已提交，等待轮询结果...")
                        task_results = api.wait_all_tasks()
                        result = task_results.get(result)
                        if not result:
                            logger.warning("❌ 通义万相任务轮询失败，尝试下一个 API")
                            continue
                    logger.info(f"✅ {api_name} 生成成功！")
                    return result
                else:
                    logger.warning(f"❌ {api_name} 返回失败，尝试下一个 API")
            except Exception as e:
                logger.error(f"❌ {api_name} 异常: {e}")
                logger.info("🔄 切换到下一个 API...")
                continue

        # 所有 API 都失败，使用备用方案
        logger.warning("⚠️  所有图片 API 均失败")
        logger.info("🎯 使用备用文字封面")
        return self.generate_simple_cover("场景", prompt[:20], output_path)
    
    def generate_images_parallel(self, prompts, output_dir, max_workers=DEFAULT_PARALLEL_WORKERS):
        """并行生成多张图片"""
        logger.info(f"并行生成 {len(prompts)} 张图片，线程数: {max_workers}")
        task_info = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._generate_single_image_task, i, prompt, output_dir): (i, prompt)
                for i, prompt in enumerate(prompts, 1)
            }
            for future in as_completed(futures):
                i, prompt = futures[future]
                try:
                    task_info.append(future.result())
                except Exception as e:
                    logger.error(f"❌ 图片 {i} 任务异常: {e}")
                    output_path = os.path.join(output_dir, f"scene_{i}.jpg")
                    backup = self.generate_simple_cover(f"场景 {i}", prompt[:20], output_path)
                    task_info.append(
                        {
                            "index": i,
                            "prompt": prompt,
                            "output_path": output_path,
                            "api_name": "Backup",
                            "result": backup,
                        }
                    )

        qwen_api = next((api for name, api in self.apis if name == "QwenWanx"), None)
        qwen_results = {}
        if qwen_api:
            with qwen_api._tasks_lock:
                pending_count = len(qwen_api.pending_tasks)
            if pending_count:
                logger.info(f"🔄 统一轮询 {pending_count} 个通义万相任务...")
                qwen_results = qwen_api.wait_all_tasks()

        final_results = []
        for item in sorted(task_info, key=lambda x: x["index"]):
            result = item["result"]
            if item["api_name"] == "QwenWanx" and result in qwen_results:
                result = qwen_results[result]

            if isinstance(result, str) and os.path.exists(result):
                final_results.append(result)
                logger.info(f"✅ 图片 {item['index']}/{len(prompts)} 完成")
                continue

            logger.warning(f"⚠️  图片 {item['index']} 最终失败，生成备用封面")
            backup = self.generate_simple_cover(
                f"场景 {item['index']}",
                item["prompt"][:20],
                item["output_path"],
            )
            final_results.append(backup)

        return final_results

    def _generate_single_image_task(self, index, prompt, output_dir):
        """单张图片任务：按 API 顺序降级尝试"""
        output_path = os.path.join(output_dir, f"scene_{index}.jpg")
        for api_name, api in self.apis:
            try:
                logger.info(f"📡 图片 {index} 尝试 {api_name} API...")
                result = api.generate_image(prompt, output_path, max_retries=1)
                if result:
                    if api_name == "QwenWanx" and isinstance(result, str) and not os.path.exists(result):
                        logger.info(f"✅ 图片 {index} {api_name} 任务已提交")
                    else:
                        logger.info(f"✅ 图片 {index} {api_name} 生成成功")
                    return {
                        "index": index,
                        "prompt": prompt,
                        "output_path": output_path,
                        "api_name": api_name,
                        "result": result,
                    }
                logger.warning(f"❌ 图片 {index} {api_name} 返回失败，尝试下一个 API")
            except Exception as e:
                logger.error(f"❌ 图片 {index} {api_name} 异常: {e}")
                continue

        logger.warning(f"⚠️  图片 {index} 所有 API 均失败，使用备用封面")
        backup_path = self.generate_simple_cover(f"场景 {index}", prompt[:20], output_path)
        return {
            "index": index,
            "prompt": prompt,
            "output_path": output_path,
            "api_name": "Backup",
            "result": backup_path,
        }
    
    def generate_simple_cover(self, title, keywords, output_path):
        """生成简单文字封面（备用），委托给公共实现。"""
        return generate_simple_cover(title, keywords, output_path)


# 工厂函数
def get_image_service():
    """获取图片生成服务实例"""
    if IMAGE_SERVICE == "pollinations":
        return PollinationsAI()
    elif IMAGE_SERVICE == "craiyon":
        return CraiyonAI()
    elif IMAGE_SERVICE == "unsplash":
        return UnsplashAPI()
    elif IMAGE_SERVICE == "huggingface":
        return HuggingFaceAPI()
    elif IMAGE_SERVICE == "multi":
        return MultiAPIImageGenerator()
    else:
        raise ImageGenerationError(f"不支持的图片服务: {IMAGE_SERVICE}")
