"""
需求理解Skill - 分析用户需求，提取主题域、维度、指标
"""

from typing import Any, Optional
from pydantic import Field

from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class RequirementAnalysisResult:
    """需求分析结果"""
    def __init__(
        self,
        subject_domain: str,
        dimensions: list[str],
        metrics: list[str],
        analysis_type: str,
        visualization_suggestions: list[str],
        confidence: float
    ):
        self.subject_domain = subject_domain
        self.dimensions = dimensions
        self.metrics = metrics
        self.analysis_type = analysis_type
        self.visualization_suggestions = visualization_suggestions
        self.confidence = confidence


class RequirementParserSkill(BaseSkill):
    """
    需求理解Skill
    
    功能：
    - 解析用户自然语言需求
    - 提取主题域
    - 识别维度和指标
    - 推荐分析类型和可视化方式
    """
    
    def __init__(self, llm_client: Optional[Any] = None):
        metadata = SkillMetadata(
            name="requirement_parser",
            description="解析用户需求，提取主题域、维度、指标等信息",
            category=SkillCategory.REQUIREMENT,
            risk_level=RiskLevel.LOW,
            requires_approval=True,
            tags=["requirement", "analysis", "nlp"]
        )
        super().__init__(metadata)
        self._llm_client = llm_client
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "requirement": {
                    "type": "string",
                    "description": "用户的自然语言需求描述"
                },
                "context": {
                    "type": "object",
                    "description": "上下文信息（可选）",
                    "properties": {
                        "user_role": {"type": "string"},
                        "department": {"type": "string"},
                        "previous_queries": {"type": "array", "items": {"type": "string"}}
                    }
                }
            },
            "required": ["requirement"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        requirement = kwargs.get("requirement", "")
        context = kwargs.get("context", {})
        
        if not requirement:
            return SkillResult(
                success=False,
                error="需求描述不能为空"
            )
        
        try:
            # 使用LLM分析需求
            analysis = await self._analyze_with_llm(requirement, context)
            
            return SkillResult(
                success=True,
                data={
                    "subject_domain": analysis.subject_domain,
                    "dimensions": analysis.dimensions,
                    "metrics": analysis.metrics,
                    "analysis_type": analysis.analysis_type,
                    "visualization_suggestions": analysis.visualization_suggestions,
                    "confidence": analysis.confidence
                },
                metadata={
                    "requirement": requirement,
                    "skill": "requirement_parser"
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"需求分析失败: {str(e)}"
            )
    
    async def _analyze_with_llm(
        self,
        requirement: str,
        context: dict[str, Any]
    ) -> RequirementAnalysisResult:
        """使用LLM分析需求"""
        
        # 构建提示词
        prompt = f"""
你是一个BI需求分析专家。请分析以下用户需求，提取关键信息。

用户需求: {requirement}

上下文信息:
- 用户角色: {context.get('user_role', '未知')}
- 部门: {context.get('department', '未知')}

请以JSON格式返回分析结果，包含以下字段：
1. subject_domain: 主题域（如：销售、财务、运营、人资等）
2. dimensions: 维度列表（如：时间、区域、产品、客户等）
3. metrics: 指标列表（如：销售额、订单量、利润率等）
4. analysis_type: 分析类型（如：趋势分析、对比分析、分布分析、漏斗分析等）
5. visualization_suggestions: 可视化建议列表（如：折线图、柱状图、饼图、地图等）
6. confidence: 置信度（0-1之间的数值）

只返回JSON，不要其他内容。
"""
        
        # 如果有LLM客户端，使用LLM分析
        if self._llm_client:
            response = await self._llm_client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            return RequirementAnalysisResult(
                subject_domain=result.get("subject_domain", ""),
                dimensions=result.get("dimensions", []),
                metrics=result.get("metrics", []),
                analysis_type=result.get("analysis_type", ""),
                visualization_suggestions=result.get("visualization_suggestions", []),
                confidence=result.get("confidence", 0.5)
            )
        
        # 没有LLM客户端，使用规则匹配
        return self._analyze_with_rules(requirement)
    
    def _analyze_with_rules(self, requirement: str) -> RequirementAnalysisResult:
        """使用规则匹配分析需求"""
        
        requirement_lower = requirement.lower()
        
        # 主题域识别
        subject_domain = "通用"
        domain_keywords = {
            "销售": ["销售", "订单", "客户", "营收", "业绩"],
            "财务": ["财务", "成本", "利润", "费用", "预算"],
            "运营": ["运营", "流量", "转化", "活跃", "留存"],
            "人资": ["人资", "员工", "招聘", "绩效", "薪资"],
            "库存": ["库存", "仓库", "出入库", "库存周转"],
        }
        
        for domain, keywords in domain_keywords.items():
            if any(kw in requirement_lower for kw in keywords):
                subject_domain = domain
                break
        
        # 维度识别
        dimensions = []
        dimension_keywords = {
            "时间": ["时间", "日期", "月", "季度", "年", "周", "日"],
            "区域": ["区域", "地区", "省份", "城市", "门店"],
            "产品": ["产品", "商品", "品类", "SKU"],
            "客户": ["客户", "用户", "会员"],
            "渠道": ["渠道", "线上", "线下", "分销"],
        }
        
        for dim, keywords in dimension_keywords.items():
            if any(kw in requirement_lower for kw in keywords):
                dimensions.append(dim)
        
        # 指标识别
        metrics = []
        metric_keywords = {
            "销售额": ["销售额", "销售金额", "营收"],
            "订单量": ["订单量", "订单数", "下单"],
            "客户数": ["客户数", "用户数", "会员数"],
            "利润": ["利润", "毛利", "净利"],
            "成本": ["成本", "费用"],
        }
        
        for metric, keywords in metric_keywords.items():
            if any(kw in requirement_lower for kw in keywords):
                metrics.append(metric)
        
        # 分析类型识别
        analysis_type = "趋势分析"
        if any(kw in requirement_lower for kw in ["对比", "比较", "同比", "环比"]):
            analysis_type = "对比分析"
        elif any(kw in requirement_lower for kw in ["分布", "占比", "构成"]):
            analysis_type = "分布分析"
        elif any(kw in requirement_lower for kw in ["漏斗", "转化", "流程"]):
            analysis_type = "漏斗分析"
        elif any(kw in requirement_lower for kw in ["趋势", "走势", "变化"]):
            analysis_type = "趋势分析"
        
        # 可视化建议
        visualization_suggestions = []
        if analysis_type == "趋势分析":
            visualization_suggestions = ["折线图", "面积图"]
        elif analysis_type == "对比分析":
            visualization_suggestions = ["柱状图", "分组柱状图"]
        elif analysis_type == "分布分析":
            visualization_suggestions = ["饼图", "环形图", "树图"]
        elif analysis_type == "漏斗分析":
            visualization_suggestions = ["漏斗图"]
        
        if "区域" in dimensions or "地区" in requirement_lower:
            visualization_suggestions.append("地图")
        
        return RequirementAnalysisResult(
            subject_domain=subject_domain,
            dimensions=dimensions,
            metrics=metrics,
            analysis_type=analysis_type,
            visualization_suggestions=visualization_suggestions,
            confidence=0.7
        )