"""
核心包单元测试
"""

import pytest
from wensight_bi_core.skill.base import BaseSkill, SkillMetadata, SkillResult, SkillCategory, RiskLevel
from wensight_bi_core.skill.registry import SkillRegistry


class TestSkillMetadata:
    """Skill元数据测试"""
    
    def test_create_metadata(self):
        """测试创建元数据"""
        metadata = SkillMetadata(
            name="test_skill",
            description="测试Skill",
            category=SkillCategory.QUERY,
            risk_level=RiskLevel.LOW
        )
        
        assert metadata.name == "test_skill"
        assert metadata.description == "测试Skill"
        assert metadata.category == SkillCategory.QUERY
        assert metadata.risk_level == RiskLevel.LOW
        assert metadata.requires_approval == False
    
    def test_metadata_with_approval(self):
        """测试需要审核的元数据"""
        metadata = SkillMetadata(
            name="dangerous_skill",
            description="危险操作",
            category=SkillCategory.ETL,
            risk_level=RiskLevel.HIGH,
            requires_approval=True
        )
        
        assert metadata.requires_approval == True
        assert metadata.risk_level == RiskLevel.HIGH


class TestSkillResult:
    """Skill结果测试"""
    
    def test_success_result(self):
        """测试成功结果"""
        result = SkillResult(
            success=True,
            data={"key": "value"}
        )
        
        assert result.success == True
        assert result.data == {"key": "value"}
        assert result.error is None
    
    def test_error_result(self):
        """测试错误结果"""
        result = SkillResult(
            success=False,
            error="执行失败"
        )
        
        assert result.success == False
        assert result.error == "执行失败"
        assert result.data is None


class MockSkill(BaseSkill):
    """模拟Skill用于测试"""
    
    def __init__(self):
        metadata = SkillMetadata(
            name="mock_skill",
            description="模拟Skill",
            category=SkillCategory.QUERY,
            risk_level=RiskLevel.LOW
        )
        super().__init__(metadata)
    
    def get_input_schema(self):
        return {
            "type": "object",
            "properties": {
                "input": {"type": "string"}
            },
            "required": ["input"]
        }
    
    async def execute(self, **kwargs):
        input_value = kwargs.get("input", "")
        return SkillResult(
            success=True,
            data={"output": input_value.upper()}
        )


class TestBaseSkill:
    """BaseSkill测试"""
    
    @pytest.mark.asyncio
    async def test_skill_execute(self):
        """测试Skill执行"""
        skill = MockSkill()
        result = await skill.execute(input="hello")
        
        assert result.success == True
        assert result.data == {"output": "HELLO"}
    
    @pytest.mark.asyncio
    async def test_skill_validate_input(self):
        """测试输入验证"""
        skill = MockSkill()
        
        # 验证schema
        schema = skill.get_input_schema()
        assert schema["type"] == "object"
        assert "input" in schema["properties"]


class TestSkillRegistry:
    """Skill注册中心测试"""
    
    def test_register_skill(self):
        """测试注册Skill"""
        registry = SkillRegistry()
        skill = MockSkill()
        
        registry.register(skill)
        
        assert "mock_skill" in registry.list_skills()
    
    def test_get_skill(self):
        """测试获取Skill"""
        registry = SkillRegistry()
        skill = MockSkill()
        registry.register(skill)
        
        retrieved = registry.get("mock_skill")
        assert retrieved is not None
        assert retrieved.metadata.name == "mock_skill"
    
    def test_unregister_skill(self):
        """测试注销Skill"""
        registry = SkillRegistry()
        skill = MockSkill()
        registry.register(skill)
        
        registry.unregister("mock_skill")
        
        assert "mock_skill" not in registry.list_skills()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])