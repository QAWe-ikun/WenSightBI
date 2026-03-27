"""
Agent API路由
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.database import get_db
from app.api.auth import get_current_user_id

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    response: str
    actions: List[Dict[str, Any]]
    suggestions: List[str]


class SkillExecuteRequest(BaseModel):
    skill_name: str
    params: Dict[str, Any]


class SkillInfo(BaseModel):
    name: str
    description: str
    category: str
    version: str
    enabled: bool


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Agent对话"""
    message = request.message.lower()
    
    # 简单的对话逻辑
    response = "我理解您的需求。"
    actions = []
    suggestions = []
    
    if "查询" in message or "数据" in message:
        response = "我可以帮您生成SQL查询。请描述您想要查询的数据。"
        actions.append({"type": "skill", "name": "sql_generator"})
        suggestions = [
            "查询本月销售额",
            "按区域统计订单量",
            "查看客户分布"
        ]
    
    elif "报表" in message or "可视化" in message:
        response = "我可以帮您创建可视化报表。请告诉我您想展示什么数据。"
        actions.append({"type": "skill", "name": "visualization_generator"})
        suggestions = [
            "创建销售趋势图",
            "生成区域分布地图",
            "制作客户分析仪表板"
        ]
    
    elif "etl" in message or "数据同步" in message:
        response = "我可以帮您配置ETL任务。请描述数据同步需求。"
        actions.append({"type": "skill", "name": "etl_generator"})
        suggestions = [
            "配置每日数据同步",
            "设置增量更新任务",
            "创建数据清洗流程"
        ]
    
    return ChatResponse(
        response=response,
        actions=actions,
        suggestions=suggestions
    )


@router.post("/skill/execute")
async def execute_skill(
    request: SkillExecuteRequest,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """执行Skill"""
    # TODO: 实现Skill执行逻辑
    return {
        "success": True,
        "skill": request.skill_name,
        "result": {},
        "requires_approval": True,
        "message": "Skill执行完成，等待审核"
    }


@router.get("/skills", response_model=List[SkillInfo])
async def get_available_skills(
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """获取可用Skills"""
    return [
        SkillInfo(
            name="requirement_parser",
            description="需求理解与分析",
            category="requirement",
            version="1.0.0",
            enabled=True
        ),
        SkillInfo(
            name="datasource_explorer",
            description="数据源探索",
            category="datasource",
            version="1.0.0",
            enabled=True
        ),
        SkillInfo(
            name="modeling_designer",
            description="建模设计",
            category="modeling",
            version="1.0.0",
            enabled=True
        ),
        SkillInfo(
            name="etl_generator",
            description="ETL生成",
            category="etl",
            version="1.0.0",
            enabled=True
        ),
        SkillInfo(
            name="visualization_generator",
            description="可视化生成",
            category="visualization",
            version="1.0.0",
            enabled=True
        ),
        SkillInfo(
            name="sql_generator",
            description="SQL生成",
            category="query",
            version="1.0.0",
            enabled=True
        )
    ]