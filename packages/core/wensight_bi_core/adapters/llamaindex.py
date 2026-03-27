"""
LlamaIndex适配器 - 支持LlamaIndex框架
"""

from typing import Any, Optional
import logging

from wensight_bi_core.adapters.base import BaseAdapter, AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class LlamaIndexAdapter(BaseAdapter):
    """
    LlamaIndex适配器
    
    支持LlamaIndex的FunctionTool和ReActAgent
    """
    
    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._init_client()
    
    def _init_client(self) -> None:
        """初始化LlamaIndex"""
        try:
            from llama_index.llms.openai import OpenAI
            self._llm = OpenAI(
                model=self._config.model,
                api_key=self._config.api_key,
                api_base=self._config.base_url,
                temperature=self._config.temperature
            )
        except ImportError:
            logger.warning("llama-index package not installed")
            self._llm = None
    
    def adapt_skill(self, skill: BaseSkill) -> Any:
        """
        转换Skill为LlamaIndex FunctionTool
        
        Args:
            skill: Skill实例
            
        Returns:
            LlamaIndex FunctionTool
        """
        return skill.to_llamaindex_format()
    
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
        调用LlamaIndex Agent
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            **kwargs: 额外参数
            
        Returns:
            LlamaIndex响应
        """
        if not self._llm:
            raise RuntimeError("LlamaIndex LLM not initialized")
        
        try:
            from llama_index.core.agent import ReActAgent
        except ImportError:
            raise RuntimeError("llama-index package not installed")
        
        # 创建Agent
        agent = ReActAgent.from_tools(
            tools,
            llm=self._llm,
            verbose=True
        )
        
        # 执行
        response = await agent.achat(prompt)
        return response
    
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析LlamaIndex响应
        
        Args:
            response: LlamaIndex响应
            
        Returns:
            统一格式响应
        """
        if hasattr(response, "response"):
            return {
                "content": str(response.response),
                "tool_calls": [],
                "sources": getattr(response, "sources", [])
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
        return str(response.response) if hasattr(response, "response") else str(response)