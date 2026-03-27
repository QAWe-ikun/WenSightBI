"""
Skill加载器 - 动态加载和实例化Skills
"""

from typing import Any, Optional, Type
from pathlib import Path
import importlib
import logging

from wensight_bi_core.skill.base import BaseSkill, SkillMetadata, SkillResult
from wensight_bi_core.skill.schema import SkillDefinition

logger = logging.getLogger(__name__)


class SkillLoader:
    """
    Skill加载器
    
    支持多种加载方式：
    - 从Python类加载
    - 从YAML定义加载
    - 从目录加载
    - 从远程仓库加载
    """
    
    @staticmethod
    def load_from_class(skill_class: Type[BaseSkill]) -> BaseSkill:
        """
        从类加载Skill
        
        Args:
            skill_class: Skill类
            
        Returns:
            Skill实例
        """
        return skill_class()
    
    @staticmethod
    def load_from_yaml(yaml_path: Path) -> tuple[SkillDefinition, Optional[BaseSkill]]:
        """
        从YAML文件加载Skill
        
        Args:
            yaml_path: YAML文件路径
            
        Returns:
            (Skill定义, Skill实例)
        """
        import yaml
        
        content = yaml_path.read_text(encoding="utf-8")
        definition = SkillDefinition.from_yaml(content)
        
        # 尝试加载执行器
        skill = SkillLoader._load_executor(definition, yaml_path.parent)
        
        return definition, skill
    
    @staticmethod
    def load_from_directory(skill_dir: Path) -> tuple[SkillDefinition, Optional[BaseSkill]]:
        """
        从目录加载Skill
        
        目录结构:
        skill_name/
        ├── skill.yaml      # Skill定义
        ├── execute.py      # 执行脚本
        └── README.md       # 文档
        
        Args:
            skill_dir: Skill目录
            
        Returns:
            (Skill定义, Skill实例)
        """
        skill_yaml = skill_dir / "skill.yaml"
        if not skill_yaml.exists():
            raise FileNotFoundError(f"skill.yaml not found in {skill_dir}")
        
        definition, skill = SkillLoader.load_from_yaml(skill_yaml)
        return definition, skill
    
    @staticmethod
    def _load_executor(definition: SkillDefinition, base_path: Path) -> Optional[BaseSkill]:
        """
        加载执行器
        
        Args:
            definition: Skill定义
            base_path: 基础路径
            
        Returns:
            Skill实例
        """
        executor_type = definition.executor.type
        entry = definition.executor.entry
        
        if executor_type == "python":
            return SkillLoader._load_python_executor(definition, base_path, entry)
        elif executor_type == "sql":
            return SkillLoader._load_sql_executor(definition, base_path, entry)
        else:
            logger.warning(f"Unsupported executor type: {executor_type}")
            return None
    
    @staticmethod
    def _load_python_executor(
        definition: SkillDefinition, 
        base_path: Path, 
        entry: str
    ) -> Optional[BaseSkill]:
        """加载Python执行器"""
        try:
            # 解析入口: module:function
            parts = entry.split(":")
            module_name = parts[0]
            class_name = parts[1] if len(parts) > 1 else "SkillExecutor"
            
            # 构建模块路径
            module_path = base_path / f"{module_name}.py"
            if not module_path.exists():
                logger.error(f"Executor module not found: {module_path}")
                return None
            
            # 动态加载模块
            spec = importlib.util.spec_from_file_location(
                f"skill_{definition.name}",
                module_path
            )
            if not spec or not spec.loader:
                return None
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # 获取执行器类
            executor_class = getattr(module, class_name, None)
            if not executor_class:
                logger.error(f"Executor class not found: {class_name}")
                return None
            
            # 创建实例
            return executor_class(definition=definition)
            
        except Exception as e:
            logger.error(f"Failed to load Python executor: {e}")
            return None
    
    @staticmethod
    def _load_sql_executor(
        definition: SkillDefinition, 
        base_path: Path, 
        entry: str
    ) -> Optional[BaseSkill]:
        """加载SQL执行器"""
        # SQL执行器使用模板文件
        sql_path = base_path / entry
        if not sql_path.exists():
            logger.error(f"SQL template not found: {sql_path}")
            return None
        
        sql_template = sql_path.read_text(encoding="utf-8")
        
        class SQLSkillExecutor(BaseSkill):
            def __init__(self, definition: SkillDefinition, template: str):
                super().__init__(SkillMetadata(
                    name=definition.name,
                    description=definition.description,
                    category=definition.category,  # type: ignore
                ))
                self._definition = definition
                self._template = template
            
            def get_input_schema(self) -> dict[str, Any]:
                return self._definition.input_schema.to_json_schema()
            
            async def execute(self, **kwargs) -> SkillResult:
                # 使用Jinja2渲染SQL模板
                from jinja2 import Template
                template = Template(self._template)
                sql = template.render(**kwargs)
                
                return SkillResult(
                    success=True,
                    data={"sql": sql},
                    metadata={"definition": self._definition.name}
                )
        
        return SQLSkillExecutor(definition, sql_template)


class DynamicSkill(BaseSkill):
    """
    动态Skill - 运行时创建的Skill
    
    用于Agent动态生成的临时Skills
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        execute_fn: Any,
        category: str = "query",
        metadata: Optional[SkillMetadata] = None
    ):
        self._name = name
        self._description = description
        self._input_schema = input_schema
        self._execute_fn = execute_fn
        self._category = category
        self._metadata = metadata
    
    @property
    def metadata(self) -> SkillMetadata:
        if not self._metadata:
            self._metadata = SkillMetadata(
                name=self._name,
                description=self._description,
                category=self._category,  # type: ignore
            )
        return self._metadata
    
    def get_input_schema(self) -> dict[str, Any]:
        return self._input_schema
    
    async def execute(self, **kwargs) -> SkillResult:
        try:
            result = await self._execute_fn(**kwargs)
            if isinstance(result, SkillResult):
                return result
            return SkillResult(success=True, data=result)
        except Exception as e:
            return SkillResult(success=False, error=str(e))