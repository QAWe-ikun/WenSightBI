"""WenSightBI Core Package"""

__version__ = "0.1.0"

from wensight_bi_core.skill.base import BaseSkill, SkillMetadata, SkillResult, SkillCategory, RiskLevel
from wensight_bi_core.skill.registry import SkillRegistry
from wensight_bi_core.skill.executor import SkillExecutor
from wensight_bi_core.connector.base import BaseConnector, ConnectorConfig
from wensight_bi_core.connector.manager import ConnectorManager

__all__ = [
    "__version__",
    # Skill
    "BaseSkill",
    "SkillMetadata",
    "SkillResult",
    "SkillCategory",
    "RiskLevel",
    "SkillRegistry",
    "SkillExecutor",
    # Connector
    "BaseConnector",
    "ConnectorConfig",
    "ConnectorManager",
]