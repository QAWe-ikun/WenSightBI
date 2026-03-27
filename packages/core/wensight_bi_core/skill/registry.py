"""
Skill注册中心 - 管理和发现Skills
"""

from typing import Optional, Type
from pathlib import Path
import importlib
import logging

from wensight_bi_core.skill.base import BaseSkill, SkillCategory, SkillMetadata
from wensight_bi_core.skill.schema import SkillDefinition

logger = logging.getLogger(__name__)


class SkillRegistry:
    """
    Skill注册中心
    
    功能：
    - 注册和管理Skills
    - 按名称/分类查找Skills
    - 从文件系统加载Skills
    - Skill版本管理
    """
    
    _instance: Optional["SkillRegistry"] = None
    
    def __init__(self, registry_path: Optional[Path] = None):
        self._skills: dict[str, BaseSkill] = {}
        self._definitions: dict[str, SkillDefinition] = {}
        self._registry_path = registry_path or Path("./skill-registry/skills")
    
    @classmethod
    def get_instance(cls) -> "SkillRegistry":
        """获取单例实例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    @classmethod
    def reset_instance(cls) -> None:
        """重置单例实例"""
        cls._instance = None
    
    def register(self, skill: BaseSkill) -> None:
        """
        注册Skill
        
        Args:
            skill: Skill实例
        """
        name = skill.name
        if name in self._skills:
            logger.warning(f"Skill '{name}' already registered, overwriting")
        self._skills[name] = skill
        logger.info(f"Registered skill: {name}")
    
    def register_class(self, skill_class: Type[BaseSkill]) -> Type[BaseSkill]:
        """
        注册Skill类（装饰器模式）
        
        Usage:
            @registry.register_class
            class MySkill(BaseSkill):
                ...
        """
        skill = skill_class()
        self.register(skill)
        return skill_class
    
    def unregister(self, name: str) -> Optional[BaseSkill]:
        """
        注销Skill
        
        Args:
            name: Skill名称
            
        Returns:
            被注销的Skill实例
        """
        skill = self._skills.pop(name, None)
        self._definitions.pop(name, None)
        if skill:
            logger.info(f"Unregistered skill: {name}")
        return skill
    
    def get(self, name: str) -> Optional[BaseSkill]:
        """
        获取Skill
        
        Args:
            name: Skill名称
            
        Returns:
            Skill实例
        """
        return self._skills.get(name)
    
    def get_definition(self, name: str) -> Optional[SkillDefinition]:
        """
        获取Skill定义
        
        Args:
            name: Skill名称
            
        Returns:
            Skill定义
        """
        return self._definitions.get(name)
    
    def list_skills(self) -> list[str]:
        """列出所有已注册的Skill名称"""
        return list(self._skills.keys())
    
    def list_by_category(self, category: SkillCategory) -> list[BaseSkill]:
        """
        按分类列出Skills
        
        Args:
            category: Skill分类
            
        Returns:
            该分类下的所有Skills
        """
        return [
            skill for skill in self._skills.values()
            if skill.category == category
        ]
    
    def list_by_risk_level(self, risk_level: str) -> list[BaseSkill]:
        """
        按风险等级列出Skills
        
        Args:
            risk_level: 风险等级
            
        Returns:
            该风险等级的所有Skills
        """
        return [
            skill for skill in self._skills.values()
            if skill.risk_level.value == risk_level
        ]
    
    def search(self, query: str) -> list[BaseSkill]:
        """
        搜索Skills
        
        Args:
            query: 搜索关键词
            
        Returns:
            匹配的Skills
        """
        query = query.lower()
        results = []
        for skill in self._skills.values():
            if (query in skill.name.lower() or 
                query in skill.description.lower() or
                any(query in tag.lower() for tag in skill.metadata.tags)):
                results.append(skill)
        return results
    
    def load_from_directory(self, path: Optional[Path] = None) -> int:
        """
        从目录加载Skills
        
        Args:
            path: Skills目录路径
            
        Returns:
            加载的Skill数量
        """
        path = path or self._registry_path
        if not path.exists():
            logger.warning(f"Skills directory not found: {path}")
            return 0
        
        count = 0
        for skill_dir in path.iterdir():
            if skill_dir.is_dir():
                try:
                    skill = self._load_skill_from_directory(skill_dir)
                    if skill:
                        self.register(skill)
                        count += 1
                except Exception as e:
                    logger.error(f"Failed to load skill from {skill_dir}: {e}")
        
        logger.info(f"Loaded {count} skills from {path}")
        return count
    
    def _load_skill_from_directory(self, skill_dir: Path) -> Optional[BaseSkill]:
        """
        从目录加载单个Skill
        
        目录结构:
        skill_name/
        ├── skill.yaml      # Skill定义
        └── execute.py      # 执行脚本
        """
        skill_yaml = skill_dir / "skill.yaml"
        if not skill_yaml.exists():
            logger.warning(f"skill.yaml not found in {skill_dir}")
            return None
        
        # 加载定义
        definition = SkillDefinition.from_yaml(skill_yaml.read_text(encoding="utf-8"))
        self._definitions[definition.name] = definition
        
        # 动态加载执行器
        executor_path = skill_dir / definition.executor.entry.split(":")[0]
        if executor_path.with_suffix(".py").exists():
            spec = importlib.util.spec_from_file_location(
                f"skill_{definition.name}",
                executor_path.with_suffix(".py")
            )
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 获取执行器类
                entry_parts = definition.executor.entry.split(":")
                if len(entry_parts) == 2:
                    executor_class = getattr(module, entry_parts[1])
                    # 创建Skill实例
                    return executor_class(definition=definition)
        
        return None
    
    def to_claude_tools(self) -> list[dict]:
        """将所有Skills转换为Claude工具格式"""
        return [skill.to_claude_format() for skill in self._skills.values()]
    
    def to_openai_tools(self) -> list[dict]:
        """将所有Skills转换为OpenAI工具格式"""
        return [skill.to_openai_format() for skill in self._skills.values()]
    
    def __len__(self) -> int:
        return len(self._skills)
    
    def __contains__(self, name: str) -> bool:
        return name in self._skills
    
    def __repr__(self) -> str:
        return f"<SkillRegistry: {len(self._skills)} skills>"


# 全局注册中心实例
registry = SkillRegistry.get_instance()