"""
Agent引擎模块 - Harness
"""

from typing import Optional, Type
from wensight_bi_core.harness.base import (
    BaseHarness,
    HarnessConfig,
    HarnessStatus,
    AgentState,
)
from wensight_bi_core.harness.openai_harness import OpenAIHarness


# Harness注册表
_HARNESSES: dict[str, Type[BaseHarness]] = {
    "openai": OpenAIHarness,
}


def get_harness(name: str) -> Type[BaseHarness]:
    """获取Harness类"""
    harness_class = _HARNESSES.get(name)
    if not harness_class:
        raise ValueError(f"Unknown harness: {name}")
    return harness_class


def create_harness(
    name: str = "openai",
    model: str = "gpt-4",
    api_key: Optional[str] = None,
    skills: Optional[list] = None,
    **kwargs
) -> BaseHarness:
    """
    创建Harness实例
    
    Args:
        name: Harness名称
        model: 模型名称
        api_key: API密钥
        skills: Skill列表
        **kwargs: 其他配置
        
    Returns:
        Harness实例
    """
    harness_class = get_harness(name)
    
    config = HarnessConfig(
        model=model,
        **kwargs
    )
    
    return harness_class(
        config=config,
        skills=skills,
        api_key=api_key
    )


__all__ = [
    "BaseHarness",
    "HarnessConfig",
    "HarnessStatus",
    "AgentState",
    "OpenAIHarness",
    "get_harness",
    "create_harness",
]