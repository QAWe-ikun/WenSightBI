"""
OpenAI适配器 - 支持OpenAI Function Calling
"""

from typing import Any, Optional
import logging
import json

from wensight_bi_core.adapters.base import BaseAdapter, AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class OpenAIAdapter(BaseAdapter):
    """
    OpenAI适配器
    
    OpenAI Function Calling格式:
    {
        "type": "function",
        "function": {
            "name": "...",
            "description": "...",
            "parameters": {...}
        }
    }
    """
    
    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._init_client()
    
    def _init_client(self) -> None:
        """初始化OpenAI客户端"""
        try:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(
                api_key=self._config.api_key,
                base_url=self._config.base_url
            )
        except ImportError:
            logger.warning("openai package not installed")
            self._client = None
    
    def adapt_skill(self, skill: BaseSkill) -> dict[str, Any]:
        """
        转换Skill为OpenAI Function格式
        
        Args:
            skill: Skill实例
            
        Returns:
            OpenAI函数定义
        """
        return skill.to_openai_format()
    
    def adapt_skills(self, skills: list[BaseSkill]) -> list[dict[str, Any]]:
        """批量转换Skills"""
        return [self.adapt_skill(skill) for skill in skills]
    
    async def invoke(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system: Optional[str] = None,
        **kwargs
    ) -> Any:
        """
        调用OpenAI API
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            system: 系统提示
            **kwargs: 额外参数
            
        Returns:
            OpenAI响应
        """
        if not self._client:
            raise RuntimeError("OpenAI client not initialized")
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        response = await self._client.chat.completions.create(
            model=self._config.model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=self._config.temperature,
            max_tokens=self._config.max_tokens,
            **kwargs
        )
        
        return response
    
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析OpenAI响应
        
        Args:
            response: OpenAI响应对象
            
        Returns:
            统一格式响应
        """
        message = response.choices[0].message
        
        result = {
            "content": message.content or "",
            "tool_calls": [],
            "finish_reason": response.choices[0].finish_reason,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        }
        
        if message.tool_calls:
            for tool_call in message.tool_calls:
                result["tool_calls"].append({
                    "id": tool_call.id,
                    "name": tool_call.function.name,
                    "arguments": json.loads(tool_call.function.arguments)
                })
        
        return result
    
    def _get_tool_call(self, response: Any) -> Optional[dict[str, Any]]:
        """提取工具调用"""
        message = response.choices[0].message
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            return {
                "id": tool_call.id,
                "name": tool_call.function.name,
                "arguments": json.loads(tool_call.function.arguments)
            }
        return None
    
    async def execute_tool_call(
        self,
        tool_call: dict[str, Any],
        skills: dict[str, BaseSkill]
    ) -> Any:
        """
        执行工具调用
        
        Args:
            tool_call: 工具调用信息
            skills: Skill字典
            
        Returns:
            执行结果
        """
        skill_name = tool_call["name"]
        arguments = tool_call["arguments"]
        
        skill = skills.get(skill_name)
        if not skill:
            return {"error": f"Unknown skill: {skill_name}"}
        
        result = await skill.execute(**arguments)
        return result.model_dump()
    
    async def run_conversation(
        self,
        prompt: str,
        skills: list[BaseSkill],
        max_turns: int = 10,
        system: Optional[str] = None
    ) -> str:
        """
        运行完整对话（自动处理工具调用）
        
        Args:
            prompt: 用户提示
            skills: Skill列表
            max_turns: 最大轮次
            system: 系统提示
            
        Returns:
            最终回复
        """
        tools = self.adapt_skills(skills)
        skills_dict = {s.name: s for s in skills}
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        for _ in range(max_turns):
            response = await self._client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )
            
            message = response.choices[0].message
            messages.append(message.model_dump())
            
            if not message.tool_calls:
                return message.content or ""
            
            # 执行工具调用
            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                skill = skills_dict.get(function_name)
                if skill:
                    result = await skill.execute(**function_args)
                    function_response = result.model_dump_json()
                else:
                    function_response = f"Error: Unknown function {function_name}"
                
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": function_response
                })
        
        return "Max turns reached"