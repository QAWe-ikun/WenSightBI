"""
Skill模块 - 统一的Skill抽象层
"""

from wensight_bi_core.skill.base import (
    BaseSkill,
    SkillResult,
    SkillMetadata,
    SkillStatus,
    SkillCategory,
    RiskLevel,
)
from wensight_bi_core.skill.schema import (
    SkillDefinition,
    InputSchema,
    OutputSchema,
    ParameterDefinition,
    ParameterType,
    ExecutorConfig,
    SkillDependency,
)
from wensight_bi_core.skill.registry import SkillRegistry, registry
from wensight_bi_core.skill.loader import SkillLoader, DynamicSkill
from wensight_bi_core.skill.executor import (
    SkillExecutor,
    AuditAwareExecutor,
    ExecutionContext,
)

__all__ = [
    # Base
    "BaseSkill",
    "SkillResult",
    "SkillMetadata",
    "SkillStatus",
    "SkillCategory",
    "RiskLevel",
    # Schema
    "SkillDefinition",
    "InputSchema",
    "OutputSchema",
    "ParameterDefinition",
    "ParameterType",
    "ExecutorConfig",
    "SkillDependency",
    # Registry
    "SkillRegistry",
    "registry",
    # Loader
    "SkillLoader",
    "DynamicSkill",
    # Executor
    "SkillExecutor",
    "AuditAwareExecutor",
    "ExecutionContext",
]