"""
框架适配器模块 - 统一不同Agent框架的接口
"""

from typing import Optional, Type
from wensight_bi_core.adapters.base import (
    BaseAdapter,
    AdapterConfig,
    FrameworkType,
)
from wensight_bi_core.adapters.claude import ClaudeAdapter
from wensight_bi_core.adapters.openai import OpenAIAdapter
from wensight_bi_core.adapters.langchain import LangChainAdapter
from wensight_bi_core.adapters.llamaindex import LlamaIndexAdapter
from wensight_bi_core.adapters.semantic_kernel import SemanticKernelAdapter


# 适配器注册表
_ADAPTERS: dict[FrameworkType, Type[BaseAdapter]] = {
    FrameworkType.CLAUDE: ClaudeAdapter,
    FrameworkType.OPENAI: OpenAIAdapter,
    FrameworkType.LANGCHAIN: LangChainAdapter,
    FrameworkType.LLAMAINDEX: LlamaIndexAdapter,
    FrameworkType.SEMANTIC_KERNEL: SemanticKernelAdapter,
}


def get_adapter(config: AdapterConfig) -> BaseAdapter:
    """
    获取适配器实例
    
    Args:
        config: 适配器配置
        
    Returns:
        适配器实例
    """
    adapter_class = _ADAPTERS.get(config.framework)
    if not adapter_class:
        raise ValueError(f"Unknown framework: {config.framework}")
    return adapter_class(config)


def create_adapter(
    framework: FrameworkType,
    model: str,
    api_key: Optional[str] = None,
    **kwargs
) -> BaseAdapter:
    """
    创建适配器
    
    Args:
        framework: 框架类型
        model: 模型名称
        api_key: API密钥
        **kwargs: 其他配置
        
    Returns:
        适配器实例
    """
    config = AdapterConfig(
        framework=framework,
        model=model,
        api_key=api_key,
        **kwargs
    )
    return get_adapter(config)


__all__ = [
    "BaseAdapter",
    "AdapterConfig",
    "FrameworkType",
    "ClaudeAdapter",
    "OpenAIAdapter",
    "LangChainAdapter",
    "LlamaIndexAdapter",
    "SemanticKernelAdapter",
    "get_adapter",
    "create_adapter",
]