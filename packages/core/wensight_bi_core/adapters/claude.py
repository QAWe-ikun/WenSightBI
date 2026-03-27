"""
Claude适配器 - 支持Anthropic Claude API
"""

from typing import Any, Optional
import logging

from wensight_bi_core.adapters.base import BaseAdapter, AdapterConfig, FrameworkType
from wensight_bi_core.skill.base import BaseSkill

logger = logging.getLogger(__name__)


class ClaudeAdapter(BaseAdapter):
    """
    Claude适配器
    
    Claude工具使用格式:
    {
        "name": "skill_name",
        "description": "...",
        "input_schema": {
            "type": "object",
            "properties": {...},
            "required": [...]
        }
    }
    """
    
    def __init__(self, config: AdapterConfig):
        super().__init__(config)
        self._init_client()
    
    def _init_client(self) -> None:
        """初始化Claude客户端"""
        try:
            import anthropic
            self._client = anthropic.Anthropic(
                api_key=self._config.api_key,
                base_url=self._config.base_url
            )
        except ImportError:
            logger.warning("anthropic package not installed")
            self._client = None
    
    def adapt_skill(self, skill: BaseSkill) -> dict[str, Any]:
        """
        转换Skill为Claude工具格式
        
        Args:
            skill: Skill实例
            
        Returns:
            Claude工具定义
        """
        return skill.to_claude_format()
    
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
        调用Claude API
        
        Args:
            prompt: 用户提示
            tools: 工具列表
            system: 系统提示
            **kwargs: 额外参数
            
        Returns:
            Claude响应
        """
        if not self._client:
            raise RuntimeError("Claude client not initialized")
        
        messages = [{"role": "user", "content": prompt}]
        
        response = self._client.messages.create(
            model=self._config.model,
            max_tokens=self._config.max_tokens,
            temperature=self._config.temperature,
            system=system or "You are a helpful BI assistant.",
            messages=messages,
            tools=tools,
            **kwargs
        )
        
        return response
    
    def parse_response(self, response: Any) -> dict[str, Any]:
        """
        解析Claude响应
        
        Args:
            response: Claude响应对象
            
        Returns:
            统一格式响应
        """
        result = {
            "content": "",
            "tool_calls": [],
            "stop_reason": response.stop_reason,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens
            }
        }
        
        for block in response.content:
            if block.type == "text":
                result["content"] = block.text
            elif block.type == "tool_use":
                result["tool_calls"].append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input
                })
        
        return result
    
    def _get_tool_call(self, response: Any) -> Optional[dict[str, Any]]:
        """提取工具调用"""
        for block in response.content:
            if block.type == "tool_use":
                return {
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input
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