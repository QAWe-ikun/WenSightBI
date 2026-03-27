"""
Semantic Kernel适配器 - 支持Microsoft Semantic Kernel框架
"""

from typing import Any, Optional
import logging

from wensight_bi_core.adapters.base import BaseAdapter, AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class SemanticKernelAdapter(BaseAdapter):
    """
    Semantic Kernel适配器
    
    支持Semantic Kernel的kernel_function和Plugins
    """
    
    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._init_client()
    
    def _init_client(self) -> None:
        """初始化Semantic Kernel"""
        try:
            import semantic_kernel as sk
            from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
            
            self._kernel = sk.Kernel()
            
            # 添加OpenAI服务
            self._kernel.add_service(
                OpenAIChatCompletion(
                    service_id="default",
                    ai_model_id=self._config.model,
                    api_key=self._config.api_key,
                    endpoint=self._config.base_url
                )
            )
        except ImportError:
            logger.warning("semantic-kernel package not installed")
            self._kernel = None
    
    def adapt_skill(self, skill: BaseSkill) -> Any:
        """
        转换Skill为Semantic Kernel函数
        
        Args:
            skill: Skill实例
            
        Returns:
            Semantic Kernel函数
        """
        return skill.to_semantic_kernel_format()
    
    def adapt_skills(self, skills: list[BaseSkill]) -> list[Any]:
        """批量转换Skills"""
        return [self.adapt_skill(skill) for skill in skills]
    
    async def invoke(
        self,
        prompt: str,
        tools: list[Any],
        **kwargs
    ) -> Any:
        """
        调用Semantic Kernel
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            **kwargs: 额外参数
            
        Returns:
            Semantic Kernel响应
        """
        if not self._kernel:
            raise RuntimeError("Semantic Kernel not initialized")
        
        # 创建插件
        plugin_name = "bi_tools"
        for i, tool in enumerate(tools):
            self._kernel.add_function(
                plugin_name=plugin_name,
                function_name=f"tool_{i}",
                function=tool
            )
        
        # 执行
        result = await self._kernel.invoke_prompt(
            prompt,
            **kwargs
        )
        
        return result
    
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析Semantic Kernel响应
        
        Args:
            response: Semantic Kernel响应
            
        Returns:
            统一格式响应
        """
        if hasattr(response, "value"):
            return {
                "content": str(response.value),
                "tool_calls": []
            }
        return {"content": str(response), "tool_calls": []}
    
    async def run_with_tools(
        self,
        prompt: str,
        skills: list[BaseSkill]
    ) -> str:
        """
        使用工具运行
        
        Args:
            prompt: 用户提示
            skills: Skill列表
            
        Returns:
            执行结果
        """
        tools = self.adapt_skills(skills)
        response = await self.invoke(prompt, tools)
        return str(response.value) if hasattr(response, "value") else str(response)