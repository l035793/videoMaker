"""
故事相关数据模型（可选的类型化视图）

当前业务流程中故事以 dict 形式流转（见 story_generator.generate_story）。
这些 dataclass 作为结构定义与序列化示例保留，未接入主流程。
"""
from dataclasses import dataclass
from typing import List


@dataclass
class Scene:
    """场景数据"""
    description: str
    image_prompt: str


@dataclass
class Story:
    """故事数据"""
    title: str
    scenes: List[Scene]
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "title": self.title,
            "scenes": [
                {"description": s.description, "image_prompt": s.image_prompt}
                for s in self.scenes
            ]
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Story':
        """从字典创建"""
        return cls(
            title=data["title"],
            scenes=[Scene(**s) for s in data["scenes"]]
        )
