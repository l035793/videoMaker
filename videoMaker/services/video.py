"""
视频合成服务
"""

import os
import math
import subprocess
from typing import List, Optional
from config import VIDEO_CONFIG
from logger import setup_logger
from exceptions import VideoCompositionError, ValidationError
from constants import VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS

logger = setup_logger()


def _find_cjk_font() -> Optional[str]:
    """
    跨平台探测可渲染中文的字体文件路径（MoviePy TextClip 需要真实字体文件）。

    Returns:
        字体文件绝对路径，未找到返回 None
    """
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",       # macOS
        "/System/Library/Fonts/STHeiti Light.ttc",  # macOS 备选
        "/System/Library/Fonts/Hiragino Sans GB.ttc",  # macOS 备选2
        "C:/Windows/Fonts/msyh.ttc",                # Windows 微软雅黑
        "C:/Windows/Fonts/simhei.ttf",              # Windows 黑体
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",  # Linux 文泉驿
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",  # Linux Noto
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


class VideoComposer:
    """视频合成器"""
    
    def __init__(self):
        self.config = VIDEO_CONFIG
    
    def compose(self, image_paths: List[str], audio_path: str, output_path: str, 
                subtitle_path: Optional[str] = None, use_ffmpeg_subtitle: bool = False) -> str:
        """
        合成视频
        
        Args:
            image_paths: 图片路径列表
            audio_path: 音频文件路径
            output_path: 输出视频路径
            subtitle_path: 字幕文件路径
            use_ffmpeg_subtitle: 是否使用 ffmpeg 烧录字幕（备选方案）
            
        Returns:
            生成的视频文件路径
            
        Raises:
            ValidationError: 参数无效
            VideoCompositionError: 视频合成失败
        """
        if not image_paths:
            raise ValidationError("图片列表不能为空")
        
        if not audio_path or not os.path.exists(audio_path):
            raise ValidationError(f"音频文件不存在: {audio_path}")
        
        if not output_path:
            raise ValidationError("输出路径不能为空")
        
        logger.info("🎬 开始合成视频...")
        
        audio = None
        video = None
        video_final = None
        
        try:
            # 加载音频 - moviepy 2.x 新 API
            from moviepy import AudioFileClip, ImageClip, TextClip, CompositeVideoClip, concatenate_videoclips
            audio = AudioFileClip(audio_path)
            duration = audio.duration
            logger.info(f"音频时长: {duration:.2f} 秒")
            
            # 处理图片
            if isinstance(image_paths, str):
                image_paths = [image_paths]
            
            # 验证图片文件
            valid_images = [img for img in image_paths if os.path.exists(img)]
            if not valid_images:
                raise ValidationError("没有有效的图片文件")
            
            num_images = len(valid_images)
            time_per_image = duration / num_images
            logger.info(f"图片数量: {num_images}, 每张显示: {time_per_image:.2f} 秒")
            
            # 创建图片片段（按配置选择等比裁剪或拉伸）
            fit_mode = self.config.get("image_fit_mode", "cover")
            clips = []
            for i, img_path in enumerate(valid_images):
                try:
                    clip = ImageClip(img_path)
                    clip = clip.with_duration(time_per_image)
                    if fit_mode == "cover":
                        clip = self._fit_cover(clip, ImageClip)
                    else:
                        clip = clip.resized((self.config["width"], self.config["height"]))
                    clips.append(clip)
                except Exception as e:
                    logger.warning(f"⚠️  图片 {img_path} 处理失败: {e}")
            
            if not clips:
                raise VideoCompositionError("没有成功处理的图片片段")
            
            # 拼接并添加音频
            video = concatenate_videoclips(clips, method="compose")
            video = video.with_audio(audio)
            video_final = video
            
            # 判断使用哪种字幕方案
            if subtitle_path and os.path.exists(subtitle_path):
                if use_ffmpeg_subtitle:
                    # 方案2: 使用 ffmpeg 烧录字幕（备选）
                    temp_output = output_path.replace('.mp4', '_temp.mp4')
                    self._render_video_without_subtitle(video, temp_output)
                    self._burn_subtitle_with_ffmpeg(temp_output, subtitle_path, output_path)
                    if os.path.exists(temp_output):
                        os.remove(temp_output)
                else:
                    # 方案1: 使用 MoviePy 添加字幕（默认）
                    video_with_subs = self._add_subtitle_with_moviepy(
                        video,
                        subtitle_path,
                        TextClip,
                        CompositeVideoClip,
                    )
                    video_final = video_with_subs
                    self._render_video(video_final, output_path)
            else:
                # 无字幕
                self._render_video(video_final, output_path)
            
            if not os.path.exists(output_path):
                raise VideoCompositionError("视频文件生成失败")
            
            logger.info(f"✅ 视频生成成功: {output_path}")
            return output_path
            
        except (ValidationError, VideoCompositionError):
            raise
        except Exception as e:
            logger.error(f"❌ 视频合成失败: {e}")
            raise VideoCompositionError(f"视频合成失败: {e}")
        finally:
            if audio:
                audio.close()
            if video_final and video_final is not video:
                video_final.close()
            if video:
                video.close()
    
    def _fit_cover(self, clip, ImageClip):
        """
        等比缩放图片至目标尺寸后居中裁剪（类似 CSS object-fit: cover），避免画面变形。

        Args:
            clip: 原始 ImageClip
            ImageClip: moviepy 的 ImageClip 类（保留参数以兼容调用方）

        Returns:
            适配后的 ImageClip
        """
        target_w = self.config["width"]
        target_h = self.config["height"]
        src_w, src_h = clip.size
        scale = max(target_w / src_w, target_h / src_h)
        # 向上取整，避免浮点误差导致尺寸小于目标而无法完整裁剪
        new_w, new_h = math.ceil(src_w * scale), math.ceil(src_h * scale)
        clip = clip.resized((new_w, new_h))
        # 居中裁剪到目标尺寸
        x_center, y_center = new_w // 2, new_h // 2
        x1 = max(0, x_center - target_w // 2)
        y1 = max(0, y_center - target_h // 2)
        return clip.cropped(
            x1=x1, y1=y1,
            width=target_w, height=target_h,
        )

    def _add_subtitle_with_moviepy(self, video, subtitle_path: str, TextClip, CompositeVideoClip):
        """方案1: 使用 MoviePy 添加字幕"""
        logger.info("正在添加字幕 (MoviePy)...")
        try:
            subtitles = self._parse_srt(subtitle_path)
            subtitle_clips = []

            # 解析字幕字体：优先使用配置路径，否则自动探测中文字体
            configured_font = self.config.get("subtitle_font", "")
            font = configured_font if configured_font and os.path.isfile(configured_font) else _find_cjk_font()
            if font is None:
                logger.warning("⚠️ 未找到中文字体，字幕可能无法正确显示中文，尝试系统默认字体")
                font = configured_font or None  # None → MoviePy 使用默认字体

            for sub in subtitles:
                txt_clip = TextClip(
                    text=sub['text'],
                    font=font,
                    font_size=self.config.get("subtitle_font_size", 48),
                    color='white',
                    stroke_color='black',
                    stroke_width=2,
                    method='caption',
                    size=(self.config["width"] - 100, None)
                )
                txt_clip = txt_clip.with_position(('center', 'bottom')).with_start(sub['start']).with_duration(sub['duration'])
                subtitle_clips.append(txt_clip)
            
            return CompositeVideoClip([video] + subtitle_clips)
        except Exception as e:
            logger.warning(f"⚠️  字幕添加失败，继续生成无字幕视频: {e}")
            return video
    
    def _burn_subtitle_with_ffmpeg(self, video_path: str, subtitle_path: str, output_path: str):
        """
        方案2: 使用 ffmpeg 烧录字幕（备选方案）
        """
        logger.info("正在烧录字幕 (ffmpeg)...")
        
        # 检查 ffmpeg 是否可用
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("❌ ffmpeg 未安装，请安装后使用此功能")
            raise VideoCompositionError("ffmpeg 未安装")
        
        # 使用绝对路径并转义（处理空格和特殊字符）
        subtitle_path_abs = os.path.abspath(subtitle_path)
        subtitle_filter_path = self._escape_ffmpeg_path(subtitle_path_abs)
        
        # 构建 ffmpeg 命令 - 简化版本，不使用 force_style
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vf', f"subtitles='{subtitle_filter_path}'",
            '-c:a', 'copy',
            '-y',
            output_path
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.info("✅ 字幕烧录成功")
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ ffmpeg 烧录失败: {e.stderr}")
            raise VideoCompositionError(f"字幕烧录失败")

    def _escape_ffmpeg_path(self, path: str) -> str:
        """
        转义 ffmpeg subtitles filter 中的路径
        """
        return (
            path
            .replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "\\'")
        )
    
    def _render_video_without_subtitle(self, video, output_path: str):
        """渲染无字幕视频（用于 ffmpeg 方案）"""
        logger.info("正在渲染视频（无字幕）...")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        video.write_videofile(
            output_path,
            fps=self.config["fps"],
            codec=self.config["codec"],
            audio_codec=self.config["audio_codec"],
            preset=self.config.get("preset", "medium"),
            threads=self.config.get("threads", 4),
            logger=None
        )
    
    def _render_video(self, video, output_path: str):
        """渲染视频"""
        logger.info("正在渲染视频...")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        video.write_videofile(
            output_path,
            fps=self.config["fps"],
            codec=self.config["codec"],
            audio_codec=self.config["audio_codec"],
            preset=self.config.get("preset", "medium"),
            threads=self.config.get("threads", 4),
            logger=None
        )
    
    def _parse_srt(self, srt_path: str) -> List[dict]:
        """解析 SRT 字幕文件"""
        try:
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            content = content.replace('\r\n', '\n').replace('\r', '\n')
            
            subtitles = []
            blocks = content.strip().split('\n\n')
            
            for block in blocks:
                lines = block.split('\n')
                if len(lines) >= 3:
                    time_line = lines[1]
                    text = ' '.join(lines[2:])
                    
                    times = time_line.split(' --> ')
                    start = self._time_to_seconds(times[0])
                    end = self._time_to_seconds(times[1])
                    
                    subtitles.append({
                        'start': start,
                        'duration': end - start,
                        'text': text
                    })
            
            return subtitles
        except Exception as e:
            logger.error(f"字幕解析失败: {e}")
            return []
    
    def _time_to_seconds(self, time_str: str) -> float:
        """将 SRT 时间格式转换为秒"""
        time_str = time_str.replace(',', '.')
        h, m, s = time_str.split(':')
        return int(h) * 3600 + int(m) * 60 + float(s)
