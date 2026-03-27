"""
Skill基类 - 统一的Skill抽象层
支持Claude/OpenAI/LangChain/LlamaIndex/Semantic Kernel
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class SkillStatus(str, Enum):
    """Skill执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class SkillCategory(str, Enum):
    """Skill分类"""
    QUERY = "query"                    # 查询类
    SCHEMA = "schema"                  # Schema探索
    VALIDATE = "validate"              # 验证类
    REQUIREMENT = "requirement"        # 需求理解
    DATASOURCE = "datasource"          # 数据源
    MODELING = "modeling"              # 建模
    ETL = "etl"                        # ETL
    VISUALIZATION = "visualization"    # 可视化
    WORKFLOW = "workflow"              # 工作流


class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "low"           # 低风险：只读查询
    MEDIUM = "medium"     # 中风险：可能影响性能
    HIGH = "high"         # 高风险：写入操作


class SkillMetadata(BaseModel):
    """Skill元数据"""
    name: str = Field(..., description="Skill名称")
    version: str = Field(default="1.0.0", description="版本号")
    description: str = Field(..., description="Skill描述")
    category: SkillCategory = Field(..., description="Skill分类")
    author: Optional[str] = Field(default=None, description="作者")
    tags: list[str] = Field(default_factory=list, description="标签")
    risk_level: RiskLevel = Field(default=RiskLevel.LOW, description="风险等级")
    requires_approval: bool = Field(default=False, description="是否需要审核")
    requires_connector: bool = Field(default=False, description="是否需要连接器")
    dependencies: list[str] = Field(default_factory=list, description="依赖的其他Skill")


class SkillResult(BaseModel):
    """Skill执行结果"""
    success: bool = Field(..., description="是否成功")
    data: Any = Field(default=None, description="返回数据")
    error: Optional[str] = Field(default=None, description="错误信息")
    metadata: dict[str, Any] = Field(default_factory=dict, description="元数据")
    execution_time_ms: Optional[float] = Field(default=None, description="执行时间(毫秒)")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


class BaseSkill(ABC):
    """
    Skill基类 - 所有Skill的统一抽象
    
    设计理念：
    - 统一的Skill定义格式
    - 自动适配Claude/OpenAI/LangChain/LlamaIndex/Semantic Kernel
    - 支持审核流程
    - 支持绩效统计
    """
    
    def __init__(self, metadata: Optional[SkillMetadata] = None):
        self._metadata = metadata or self._get_default_metadata()
        self._connector = None
    
    @property
    def metadata(self) -> SkillMetadata:
        """获取Skill元数据"""
        return self._metadata
    
    @property
    def name(self) -> str:
        """Skill名称"""
        return self._metadata.name
    
    @property
    def description(self) -> str:
        """Skill描述"""
        return self._metadata.description
    
    @property
    def category(self) -> SkillCategory:
        """Skill分类"""
        return self._metadata.category
    
    @property
    def risk_level(self) -> RiskLevel:
        """风险等级"""
        return self._metadata.risk_level
    
    @property
    def requires_approval(self) -> bool:
        """是否需要审核"""
        return self._metadata.requires_approval
    
    @abstractmethod
    def get_input_schema(self) -> dict[str, Any]:
        """
        获取输入参数Schema (JSON Schema格式)
        用于Agent理解如何调用此Skill
        """
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> SkillResult:
        """
        执行Skill
        
        Args:
            **kwargs: 输入参数
            
        Returns:
            SkillResult: 执行结果
        """
        pass
    
    def _get_default_metadata(self) -> SkillMetadata:
        """获取默认元数据"""
        return SkillMetadata(
            name=self.__class__.__name__,
            description=self.__doc__ or "No description",
            category=SkillCategory.QUERY,
        )
    
    def set_connector(self, connector: Any) -> None:
        """设置连接器"""
        self._connector = connector
    
    def get_connector(self, connector_name: Optional[str] = None) -> Any:
        """获取连接器"""
        if self._connector:
            return self._connector
        # 从连接器管理器获取
        from wensight_bi_core.connector.manager import ConnectorManager
        manager = ConnectorManager.get_instance()
        return manager.get_connector(connector_name)
    
    def to_claude_format(self) -> dict[str, Any]:
        """
        转换为Claude工具格式
        {
            "name": "skill_name",
            "description": "...",
            "input_schema": {...}
        }
        """
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.get_input_schema()
        }
    
    def to_openai_format(self) -> dict[str, Any]:
        """
        转换为OpenAI Function Calling格式
        {
            "type": "function",
            "function": {
                "name": "...",
                "description": "...",
                "parameters": {...}
            }
        }
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.get_input_schema()
            }
        }
    
    def to_langchain_format(self) -> Any:
        """转换为LangChain Tool格式"""
        try:
            from langchain.tools import StructuredTool
        except ImportError:
            raise ImportError("langchain is required for LangChain format")
        
        return StructuredTool(
            name=self.name,
            description=self.description,
            args_schema=self.get_input_schema(),
            func=lambda **kwargs: self.execute(**kwargs)
        )
    
    def to_llamaindex_format(self) -> Any:
        """转换为LlamaIndex FunctionTool格式"""
        try:
            from llama_index.core.tools import FunctionTool
        except ImportError:
            raise ImportError("llama-index is required for LlamaIndex format")
        
        return FunctionTool.from_defaults(
            fn=self.execute,
            name=self.name,
            description=self.description
        )
    
    def to_semantic_kernel_format(self) -> Any:
        """转换为Semantic Kernel函数格式"""
        # Semantic Kernel使用装饰器方式，这里返回可调用的函数
        import inspect
        
        async def kernel_function(**kwargs):
            return await self.execute(**kwargs)
        
        kernel_function.__name__ = self.name
        kernel_function.__doc__ = self.description
        kernel_function.__annotations__ = {}
        
        return kernel_function
    
    def __repr__(self) -> str:
        return f"<Skill: {self.name} ({self.category.value})>"