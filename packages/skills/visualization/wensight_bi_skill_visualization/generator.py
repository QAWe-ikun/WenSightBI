"""
可视化生成Skill - 生成图表配置和仪表板
"""

from typing import Any, Optional
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class VisualizationGeneratorSkill(BaseSkill):
    """
    可视化生成Skill
    
    功能：
    - 推荐图表类型
    - 生成图表配置
    - 生成仪表板布局
    - 生成交互配置
    """
    
    def __init__(self, llm_client: Optional[Any] = None):
        metadata = SkillMetadata(
            name="visualization_generator",
            description="生成可视化图表配置和仪表板布局",
            category=SkillCategory.VISUALIZATION,
            risk_level=RiskLevel.LOW,
            requires_approval=True,
            tags=["visualization", "chart", "dashboard", "echarts"]
        )
        super().__init__(metadata)
        self._llm_client = llm_client
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "requirement_analysis": {
                    "type": "object",
                    "description": "需求分析结果"
                },
                "query_result": {
                    "type": "object",
                    "description": "查询结果数据",
                    "properties": {
                        "columns": {"type": "array", "items": {"type": "string"}},
                        "rows": {"type": "array", "items": {"type": "object"}}
                    }
                },
                "visualization_hints": {
                    "type": "object",
                    "description": "可视化提示",
                    "properties": {
                        "preferred_chart": {"type": "string"},
                        "color_scheme": {"type": "string"},
                        "interactive": {"type": "boolean"}
                    }
                }
            },
            "required": ["requirement_analysis", "query_result"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        requirement_analysis = kwargs.get("requirement_analysis", {})
        query_result = kwargs.get("query_result", {})
        visualization_hints = kwargs.get("visualization_hints", {})
        
        try:
            # 推荐图表类型
            chart_recommendations = self._recommend_charts(
                requirement_analysis,
                query_result
            )
            
            # 生成图表配置
            chart_configs = self._generate_chart_configs(
                chart_recommendations,
                query_result,
                visualization_hints
            )
            
            # 生成仪表板布局
            dashboard_layout = self._generate_dashboard_layout(
                chart_configs,
                requirement_analysis
            )
            
            # 生成交互配置
            interactions = self._generate_interactions(
                chart_configs,
                requirement_analysis
            )
            
            return SkillResult(
                success=True,
                data={
                    "chart_recommendations": chart_recommendations,
                    "chart_configs": chart_configs,
                    "dashboard_layout": dashboard_layout,
                    "interactions": interactions
                },
                metadata={
                    "skill": "visualization_generator",
                    "chart_count": len(chart_configs)
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"可视化生成失败: {str(e)}"
            )
    
    def _recommend_charts(
        self,
        requirement_analysis: dict[str, Any],
        query_result: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """推荐图表类型"""
        
        analysis_type = requirement_analysis.get("analysis_type", "趋势分析")
        dimensions = requirement_analysis.get("dimensions", [])
        metrics = requirement_analysis.get("metrics", [])
        columns = query_result.get("columns", [])
        
        recommendations = []
        
        # 根据分析类型推荐
        if analysis_type == "趋势分析":
            recommendations.append({
                "type": "line",
                "name": "趋势折线图",
                "priority": 1,
                "reason": "适合展示数据随时间变化的趋势",
                "config": {
                    "xAxis": "时间维度",
                    "yAxis": metrics[0] if metrics else "数值",
                    "series": dimensions if len(dimensions) > 1 else ["数值"]
                }
            })
            recommendations.append({
                "type": "area",
                "name": "面积图",
                "priority": 2,
                "reason": "强调趋势的累积效果"
            })
        
        elif analysis_type == "对比分析":
            recommendations.append({
                "type": "bar",
                "name": "柱状图",
                "priority": 1,
                "reason": "适合对比不同类别的数值",
                "config": {
                    "xAxis": dimensions[0] if dimensions else "类别",
                    "yAxis": metrics[0] if metrics else "数值"
                }
            })
            recommendations.append({
                "type": "grouped_bar",
                "name": "分组柱状图",
                "priority": 2,
                "reason": "适合多维度对比"
            })
        
        elif analysis_type == "分布分析":
            recommendations.append({
                "type": "pie",
                "name": "饼图",
                "priority": 1,
                "reason": "适合展示占比分布",
                "config": {
                    "dimension": dimensions[0] if dimensions else "类别",
                    "metric": metrics[0] if metrics else "数值"
                }
            })
            recommendations.append({
                "type": "treemap",
                "name": "树图",
                "priority": 2,
                "reason": "适合展示层级分布"
            })
        
        elif analysis_type == "漏斗分析":
            recommendations.append({
                "type": "funnel",
                "name": "漏斗图",
                "priority": 1,
                "reason": "适合展示转化流程"
            })
        
        # 根据维度推荐
        if "区域" in dimensions or "地区" in str(columns):
            recommendations.append({
                "type": "map",
                "name": "地图",
                "priority": 2,
                "reason": "适合展示地理分布"
            })
        
        return recommendations
    
    def _generate_chart_configs(
        self,
        chart_recommendations: list[dict[str, Any]],
        query_result: dict[str, Any],
        visualization_hints: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """生成图表配置"""
        
        rows = query_result.get("rows", [])
        columns = query_result.get("columns", [])
        color_scheme = visualization_hints.get("color_scheme", "default")
        
        configs = []
        
        for rec in chart_recommendations[:3]:  # 最多生成3个图表
            chart_type = rec["type"]
            
            if chart_type == "line":
                config = self._generate_line_chart(rows, columns, rec)
            elif chart_type == "bar":
                config = self._generate_bar_chart(rows, columns, rec)
            elif chart_type == "pie":
                config = self._generate_pie_chart(rows, columns, rec)
            elif chart_type == "map":
                config = self._generate_map_chart(rows, columns, rec)
            else:
                config = self._generate_generic_chart(chart_type, rows, columns, rec)
            
            configs.append(config)
        
        return configs
    
    def _generate_line_chart(
        self,
        rows: list[dict[str, Any]],
        columns: list[str],
        recommendation: dict[str, Any]
    ) -> dict[str, Any]:
        """生成折线图配置"""
        
        # 提取X轴数据（假设第一个维度列）
        x_data = [row.get(columns[0], str(i)) for i, row in enumerate(rows)]
        
        # 提取Y轴数据（假设最后一个数值列）
        y_data = [row.get(columns[-1], 0) for row in rows]
        
        return {
            "id": f"chart_line_{recommendation['priority']}",
            "type": "line",
            "title": recommendation.get("name", "趋势图"),
            "echarts": {
                "title": {
                    "text": recommendation.get("name", ""),
                    "left": "center"
                },
                "tooltip": {
                    "trigger": "axis"
                },
                "legend": {
                    "data": [columns[-1]] if columns else [],
                    "bottom": 0
                },
                "xAxis": {
                    "type": "category",
                    "data": x_data,
                    "axisLabel": {
                        "rotate": 45
                    }
                },
                "yAxis": {
                    "type": "value"
                },
                "series": [{
                    "name": columns[-1] if columns else "数值",
                    "type": "line",
                    "data": y_data,
                    "smooth": True,
                    "itemStyle": {
                        "color": "#1890ff"
                    },
                    "areaStyle": {
                        "opacity": 0.3
                    }
                }]
            },
            "interactions": {
                "zoom": True,
                "tooltip": True,
                "legend": True
            }
        }
    
    def _generate_bar_chart(
        self,
        rows: list[dict[str, Any]],
        columns: list[str],
        recommendation: dict[str, Any]
    ) -> dict[str, Any]:
        """生成柱状图配置"""
        
        x_data = [row.get(columns[0], str(i)) for i, row in enumerate(rows)]
        y_data = [row.get(columns[-1], 0) for row in rows]
        
        return {
            "id": f"chart_bar_{recommendation['priority']}",
            "type": "bar",
            "title": recommendation.get("name", "柱状图"),
            "echarts": {
                "title": {
                    "text": recommendation.get("name", ""),
                    "left": "center"
                },
                "tooltip": {
                    "trigger": "axis"
                },
                "xAxis": {
                    "type": "category",
                    "data": x_data,
                    "axisLabel": {
                        "rotate": 45
                    }
                },
                "yAxis": {
                    "type": "value"
                },
                "series": [{
                    "name": columns[-1] if columns else "数值",
                    "type": "bar",
                    "data": y_data,
                    "itemStyle": {
                        "color": "#1890ff"
                    },
                    "label": {
                        "show": True,
                        "position": "top"
                    }
                }]
            }
        }
    
    def _generate_pie_chart(
        self,
        rows: list[dict[str, Any]],
        columns: list[str],
        recommendation: dict[str, Any]
    ) -> dict[str, Any]:
        """生成饼图配置"""
        
        data = [
            {"name": row.get(columns[0], str(i)), "value": row.get(columns[-1], 0)}
            for i, row in enumerate(rows)
        ]
        
        return {
            "id": f"chart_pie_{recommendation['priority']}",
            "type": "pie",
            "title": recommendation.get("name", "饼图"),
            "echarts": {
                "title": {
                    "text": recommendation.get("name", ""),
                    "left": "center"
                },
                "tooltip": {
                    "trigger": "item",
                    "formatter": "{b}: {c} ({d}%)"
                },
                "legend": {
                    "orient": "vertical",
                    "left": "left"
                },
                "series": [{
                    "type": "pie",
                    "radius": ["40%", "70%"],
                    "avoidLabelOverlap": False,
                    "itemStyle": {
                        "borderRadius": 10,
                        "borderColor": "#fff",
                        "borderWidth": 2
                    },
                    "label": {
                        "show": True,
                        "formatter": "{b}: {d}%"
                    },
                    "data": data
                }]
            }
        }
    
    def _generate_map_chart(
        self,
        rows: list[dict[str, Any]],
        columns: list[str],
        recommendation: dict[str, Any]
    ) -> dict[str, Any]:
        """生成地图配置"""
        
        data = [
            {"name": row.get("region", row.get(columns[0], "")), "value": row.get(columns[-1], 0)}
            for row in rows
        ]
        
        return {
            "id": f"chart_map_{recommendation['priority']}",
            "type": "map",
            "title": recommendation.get("name", "地图"),
            "echarts": {
                "title": {
                    "text": recommendation.get("name", ""),
                    "left": "center"
                },
                "tooltip": {
                    "trigger": "item"
                },
                "visualMap": {
                    "min": 0,
                    "max": max(d["value"] for d in data) if data else 100,
                    "left": "left",
                    "top": "bottom",
                    "text": ["高", "低"],
                    "calculable": True
                },
                "series": [{
                    "type": "map",
                    "map": "china",
                    "roam": True,
                    "label": {
                        "show": True
                    },
                    "data": data
                }]
            }
        }
    
    def _generate_generic_chart(
        self,
        chart_type: str,
        rows: list[dict[str, Any]],
        columns: list[str],
        recommendation: dict[str, Any]
    ) -> dict[str, Any]:
        """生成通用图表配置"""
        
        return {
            "id": f"chart_{chart_type}_{recommendation['priority']}",
            "type": chart_type,
            "title": recommendation.get("name", f"{chart_type}图"),
            "data": {
                "rows": rows,
                "columns": columns
            },
            "config": recommendation.get("config", {})
        }
    
    def _generate_dashboard_layout(
        self,
        chart_configs: list[dict[str, Any]],
        requirement_analysis: dict[str, Any]
    ) -> dict[str, Any]:
        """生成仪表板布局"""
        
        widgets = []
        
        for i, config in enumerate(chart_configs):
            # 根据图表类型确定大小
            if config["type"] == "map":
                width, height = 12, 8
            elif config["type"] == "pie":
                width, height = 6, 6
            else:
                width, height = 8, 6
            
            # 计算位置
            row = i // 2
            col = (i % 2) * 6
            
            widgets.append({
                "id": config["id"],
                "type": "chart",
                "chart_id": config["id"],
                "position": {
                    "x": col,
                    "y": row * 6,
                    "w": width,
                    "h": height
                },
                "title": config.get("title", "")
            })
        
        return {
            "title": f"{requirement_analysis.get('subject_domain', '数据')}分析仪表板",
            "layout": "grid",
            "columns": 12,
            "row_height": 60,
            "widgets": widgets,
            "filters": [
                {
                    "id": "date_filter",
                    "type": "date_range",
                    "label": "日期范围",
                    "default": "last_30_days"
                },
                {
                    "id": "region_filter",
                    "type": "select",
                    "label": "区域",
                    "options": "dynamic"
                }
            ],
            "refresh_interval": 300  # 5分钟刷新
        }
    
    def _generate_interactions(
        self,
        chart_configs: list[dict[str, Any]],
        requirement_analysis: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """生成交互配置"""
        
        interactions = []
        
        # 筛选交互
        interactions.append({
            "type": "filter",
            "name": "全局筛选",
            "description": "点击图表元素筛选其他图表",
            "config": {
                "trigger": "click",
                "affects": "all",
                "field": "auto_detect"
            }
        })
        
        # 钻取交互
        dimensions = requirement_analysis.get("dimensions", [])
        if len(dimensions) > 1:
            interactions.append({
                "type": "drill_down",
                "name": "下钻分析",
                "description": "点击下钻查看更详细数据",
                "config": {
                    "levels": dimensions,
                    "trigger": "click"
                }
            })
        
        # 导出交互
        interactions.append({
            "type": "export",
            "name": "数据导出",
            "description": "导出图表数据",
            "config": {
                "formats": ["excel", "csv", "image"],
                "include_title": True
            }
        })
        
        return interactions