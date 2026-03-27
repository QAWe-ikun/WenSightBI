"""
LangChain适配器 - 支持LangChain框架
"""

from typing import Any, Optional
import logging

from wensight_bi_core.adapters.base import BaseAdapter, AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class LangChainAdapter(BaseAdapter):
    """
    LangChain适配器
    
    支持LangChain的StructuredTool和Agent
    """
    
    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._init_client()
    
    def _init_client(self) -> None:
        """初始化LangChain"""
        try:
            from langchain_openai import ChatOpenAI
            self._llm = ChatOpenAI(
                model=self._config.model,
                api_key=self._config.api_key,
                base_url=self._config.base_url,
                temperature=self._config.temperature
            )
        except ImportError:
            logger.warning("langchain or langchain-openai package not installed")
            self._llm = None
    
    def adapt_skill(self, skill: BaseSkill) -> Any:
        """
        转换Skill为LangChain Tool
        
        Args:
            skill: Skill实例
            
        Returns:
            LangChain StructuredTool
        """
        return skill.to_langchain_format()
    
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
        调用LangChain Agent
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            **kwargs: 额外参数
            
        Returns:
            LangChain响应
        """
        if not self._llm:
            raise RuntimeError("LangChain LLM not initialized")
        
        try:
            from langchain.agents import AgentExecutor, create_tool_calling_agent
            from langchain_core.prompts import ChatPromptTemplate
        except ImportError:
            raise RuntimeError("langchain package not installed")
        
        # 创建提示模板
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful BI assistant."),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])
        
        # 创建Agent
        agent = create_tool_calling_agent(self._llm, tools, prompt_template)
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        
        # 执行
        result = await agent_executor.ainvoke({"input": prompt})
        return result
    
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析LangChain响应
        
        Args:
            response: LangChain响应
            
        Returns:
            统一格式响应
        """
        if isinstance(response, dict):
            return {
                "content": response.get("output", ""),
                "tool_calls": [],
                "intermediate_steps": response.get("intermediate_steps", [])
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
        result = await self.invoke(prompt, tools)
        return result.get("output", "")