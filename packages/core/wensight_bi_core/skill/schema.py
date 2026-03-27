"""
Skill定义Schema - YAML/JSON格式的Skill定义
"""

from typing import Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class ParameterType(str, Enum):
    """参数类型"""
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


class ParameterDefinition(BaseModel):
    """参数定义"""
    type: ParameterType = Field(..., description="参数类型")
    description: str = Field(..., description="参数描述")
    required: bool = Field(default=True, description="是否必填")
    default: Optional[Any] = Field(default=None, description="默认值")
    enum: Optional[list[Any]] = Field(default=None, description="枚举值")
    minimum: Optional[float] = Field(default=None, description="最小值(数字类型)")
    maximum: Optional[float] = Field(default=None, description="最大值(数字类型)")
    minLength: Optional[int] = Field(default=None, description="最小长度(字符串类型)")
    maxLength: Optional[int] = Field(default=None, description="最大长度(字符串类型)")
    pattern: Optional[str] = Field(default=None, description="正则表达式(字符串类型)")
    items: Optional[dict[str, Any]] = Field(default=None, description="数组元素定义")
    properties: Optional[dict[str, Any]] = Field(default=None, description="对象属性定义")


class InputSchema(BaseModel):
    """输入Schema"""
    type: str = Field(default="object", description="类型")
    properties: dict[str, ParameterDefinition] = Field(
        default_factory=dict,
        description="参数定义"
    )
    required: list[str] = Field(default_factory=list, description="必填参数列表")
    
    def to_json_schema(self) -> dict[str, Any]:
        """转换为JSON Schema格式"""
        properties = {}
        for name, param in self.properties.items():
            prop = {
                "type": param.type.value,
                "description": param.description
            }
            if param.enum:
                prop["enum"] = param.enum
            if param.minimum is not None:
                prop["minimum"] = param.minimum
            if param.maximum is not None:
                prop["maximum"] = param.maximum
            if param.minLength is not None:
                prop["minLength"] = param.minLength
            if param.maxLength is not None:
                prop["maxLength"] = param.maxLength
            if param.pattern:
                prop["pattern"] = param.pattern
            if param.items:
                prop["items"] = param.items
            if param.properties:
                prop["properties"] = param.properties
            properties[name] = prop
        
        return {
            "type": self.type,
            "properties": properties,
            "required": self.required
        }


class OutputSchema(BaseModel):
    """输出Schema"""
    type: str = Field(default="object", description="类型")
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="输出属性定义"
    )
    description: Optional[str] = Field(default=None, description="输出描述")


class ExecutorConfig(BaseModel):
    """执行器配置"""
    type: str = Field(..., description="执行器类型: python/javascript/sql")
    entry: str = Field(..., description="入口函数: module:function")
    timeout: int = Field(default=300, description="超时时间(秒)")
    retry: int = Field(default=0, description="重试次数")
    env: dict[str, str] = Field(default_factory=dict, description="环境变量")


class SkillDependency(BaseModel):
    """Skill依赖"""
    connector: Optional[str] = Field(default=None, description="依赖的连接器")
    skills: list[str] = Field(default_factory=list, description="依赖的其他Skill")
    packages: list[str] = Field(default_factory=list, description="依赖的Python包")


class SkillDefinition(BaseModel):
    """
    Skill定义 - 完整的Skill配置
    
    可从YAML文件加载:
    ```yaml
    name: query_postgresql
    version: 1.0.0
    description: 执行PostgreSQL查询语句
    category: query
    risk_level: medium
    requires_approval: true
    
    input_schema:
      properties:
        sql:
          type: string
          description: SQL查询语句
          required: true
        limit:
          type: integer
          description: 返回结果限制
          default: 100
    
    output_schema:
      properties:
        rows:
          type: array
        columns:
          type: array
    
    executor:
      type: python
      entry: execute.py:QueryExecutor
    
    dependencies:
      connector: postgresql
      packages:
        - psycopg2>=2.9.0
    ```
    """
    name: str = Field(..., description="Skill名称")
    version: str = Field(default="1.0.0", description="版本号")
    description: str = Field(..., description="Skill描述")
    author: Optional[str] = Field(default=None, description="作者")
    tags: list[str] = Field(default_factory=list, description="标签")
    category: str = Field(default="query", description="Skill分类")
    risk_level: str = Field(default="low", description="风险等级: low/medium/high")
    requires_approval: bool = Field(default=False, description="是否需要审核")
    
    input_schema: InputSchema = Field(
        default_factory=InputSchema,
        description="输入参数Schema"
    )
    output_schema: Optional[OutputSchema] = Field(
        default=None,
        description="输出Schema"
    )
    
    executor: ExecutorConfig = Field(
        ...,
        description="执行器配置"
    )
    
    dependencies: SkillDependency = Field(
        default_factory=SkillDependency,
        description="依赖配置"
    )
    
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="额外元数据"
    )
    
    def to_yaml(self) -> str:
        """转换为YAML格式"""
        import yaml
        return yaml.dump(self.model_dump(), default_flow_style=False, allow_unicode=True)
    
    @classmethod
    def from_yaml(cls, yaml_content: str) -> "SkillDefinition":
        """从YAML加载"""
        import yaml
        data = yaml.safe_load(yaml_content)
        return cls(**data)
    
    def to_json(self) -> str:
        """转换为JSON格式"""
        return self.model_dump_json(indent=2)
    
    @classmethod
    def from_json(cls, json_content: str) -> "SkillDefinition":
        """从JSON加载"""
        return cls.model_validate_json(json_content)