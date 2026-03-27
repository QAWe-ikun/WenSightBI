"""
框架适配器基类 - 统一不同Agent框架的接口
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, Type
from pydantic import BaseModel
from enum import Enum

from wensight_bi_core.skill.base import BaseSkill


class FrameworkType(str, Enum):
    """支持的框架类型"""
    CLAUDE = "claude"
    OPENAI = "openai"
    LANGCHAIN = "langchain"
    LLAMAINDEX = "llamaindex"
    SEMANTIC_KERNEL = "semantic_kernel"


class AdapterConfig(BaseModel):
    """适配器配置"""
    framework: FrameworkType
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 60
    extra: dict[str, Any] = {}


class BaseAdapter(ABC):
    """
    框架适配器基类
    
    将统一的Skill定义转换为各框架的原生格式
    """
    
    def __init__(self, config: AdapterConfig):
        self._config = config
        self._client: Any = None
    
    @property
    def framework(self) -> FrameworkType:
        return self._config.framework
    
    @property
    def model(self) -> str:
        return self._config.model
    
    @abstractmethod
    def adapt_skill(self, skill: BaseSkill) -> Any:
        """
        将Skill转换为框架原生格式
        
        Args:
            skill: Skill实例
            
        Returns:
            框架原生的工具/函数对象
        """
        pass
    
    @abstractmethod
    def adapt_skills(self, skills: list[BaseSkill]) -> list[Any]:
        """
        批量转换Skills
        
        Args:
            skills: Skill列表
            
        Returns:
            框架原生工具列表
        """
        pass
    
    @abstractmethod
    async def invoke(
        self,
        prompt: str,
        tools: list[Any],
        **kwargs
    ) -> Any:
        """
        调用Agent执行
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            **kwargs: 额外参数
            
        Returns:
            执行结果
        """
        pass
    
    @abstractmethod
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析响应
        
        Args:
            response: 框架原生响应
            
        Returns:
            统一格式的响应
        """
        pass
    
    def _get_tool_call(self, response: Any) -> Optional[dict[str, Any]]:
        """
        从响应中提取工具调用
        
        Args:
            response: 框架原生响应
            
        Returns:
            工具调用信息
        """
        return None