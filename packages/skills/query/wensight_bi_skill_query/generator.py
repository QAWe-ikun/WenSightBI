"""
SQL生成Skill - 根据需求生成SQL查询
"""

from typing import Any, Optional
from wensight_bi_core.skill.base import BaseSkill, SkillResult, SkillMetadata, SkillCategory, RiskLevel


class SQLGeneratorSkill(BaseSkill):
    """
    SQL生成Skill
    
    功能：
    - 根据自然语言生成SQL
    - 支持多种数据库方言
    - SQL优化和验证
    - 安全检查（防止SQL注入）
    """
    
    def __init__(self, llm_client: Optional[Any] = None):
        metadata = SkillMetadata(
            name="sql_generator",
            description="根据自然语言需求生成SQL查询语句",
            category=SkillCategory.QUERY,
            risk_level=RiskLevel.HIGH,
            requires_approval=True,
            tags=["sql", "query", "generation"]
        )
        super().__init__(metadata)
        self._llm_client = llm_client
    
    def get_input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "requirement": {
                    "type": "string",
                    "description": "自然语言查询需求"
                },
                "schema_info": {
                    "type": "object",
                    "description": "数据库Schema信息",
                    "properties": {
                        "tables": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "columns": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    }
                },
                "dialect": {
                    "type": "string",
                    "enum": ["postgresql", "mysql", "clickhouse", "sqlite"],
                    "default": "postgresql",
                    "description": "数据库方言"
                },
                "context": {
                    "type": "object",
                    "description": "上下文信息"
                }
            },
            "required": ["requirement"]
        }
    
    async def execute(self, **kwargs) -> SkillResult:
        requirement = kwargs.get("requirement", "")
        schema_info = kwargs.get("schema_info", {})
        dialect = kwargs.get("dialect", "postgresql")
        context = kwargs.get("context", {})
        
        if not requirement:
            return SkillResult(
                success=False,
                error="查询需求不能为空"
            )
        
        try:
            # 生成SQL
            sql = await self._generate_sql(requirement, schema_info, dialect, context)
            
            # 安全检查
            security_check = self._security_check(sql)
            if not security_check["safe"]:
                return SkillResult(
                    success=False,
                    error=f"SQL安全检查失败: {security_check['reason']}"
                )
            
            # SQL优化
            optimized_sql = self._optimize_sql(sql, dialect)
            
            # 验证SQL语法
            validation = self._validate_sql(optimized_sql, dialect)
            
            return SkillResult(
                success=True,
                data={
                    "sql": optimized_sql,
                    "dialect": dialect,
                    "security_check": security_check,
                    "validation": validation,
                    "explanation": self._explain_sql(optimized_sql)
                },
                metadata={
                    "skill": "sql_generator",
                    "requirement": requirement
                }
            )
        except Exception as e:
            return SkillResult(
                success=False,
                error=f"SQL生成失败: {str(e)}"
            )
    
    async def _generate_sql(
        self,
        requirement: str,
        schema_info: dict[str, Any],
        dialect: str,
        context: dict[str, Any]
    ) -> str:
        """生成SQL"""
        
        # 如果有LLM客户端，使用LLM生成
        if self._llm_client:
            return await self._generate_with_llm(requirement, schema_info, dialect)
        
        # 否则使用规则生成
        return self._generate_with_rules(requirement, schema_info)
    
    async def _generate_with_llm(
        self,
        requirement: str,
        schema_info: dict[str, Any],
        dialect: str
    ) -> str:
        """使用LLM生成SQL"""
        
        schema_str = ""
        if schema_info and "tables" in schema_info:
            for table in schema_info["tables"]:
                schema_str += f"表 {table['name']} ({', '.join(table.get('columns', []))})\n"
        
        prompt = f"""
你是一个SQL专家。请根据用户需求生成SQL查询语句。

数据库类型: {dialect}

数据库Schema:
{schema_str if schema_str else '无Schema信息'}

用户需求: {requirement}

请只返回SQL语句，不要其他解释。
"""
        
        response = await self._llm_client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )
        
        return response.choices[0].message.content.strip()
    
    def _generate_with_rules(
        self,
        requirement: str,
        schema_info: dict[str, Any]
    ) -> str:
        """使用规则生成SQL"""
        
        requirement_lower = requirement.lower()
        
        # 简单的规则匹配
        tables = schema_info.get("tables", [])
        table_name = tables[0]["name"] if tables else "data_table"
        
        # 聚合函数识别
        aggregation = "COUNT(*)"
        if "销售额" in requirement or "金额" in requirement:
            aggregation = "SUM(amount)"
        elif "平均" in requirement:
            aggregation = "AVG(amount)"
        elif "最大" in requirement:
            aggregation = "MAX(amount)"
        elif "最小" in requirement:
            aggregation = "MIN(amount)"
        
        # 分组识别
        group_by = ""
        if "按" in requirement:
            if "区域" in requirement:
                group_by = "GROUP BY region"
            elif "产品" in requirement:
                group_by = "GROUP BY product_id"
            elif "时间" in requirement or "月" in requirement:
                group_by = "GROUP BY DATE_TRUNC('month', created_at)"
            elif "部门" in requirement:
                group_by = "GROUP BY department"
        
        # 时间过滤
        where_clause = ""
        if "本月" in requirement:
            where_clause = "WHERE created_at >= DATE_TRUNC('month', CURRENT_DATE)"
        elif "本年" in requirement:
            where_clause = "WHERE created_at >= DATE_TRUNC('year', CURRENT_DATE)"
        elif "最近" in requirement:
            where_clause = "WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'"
        
        # 排序
        order_by = ""
        if "排名" in requirement or "前" in requirement:
            order_by = f"ORDER BY {aggregation} DESC"
        
        # 限制
        limit = ""
        if "前10" in requirement:
            limit = "LIMIT 10"
        elif "前5" in requirement:
            limit = "LIMIT 5"
        
        # 构建SQL
        sql = f"SELECT {aggregation} as value\nFROM {table_name}\n{where_clause}\n{group_by}\n{order_by}\n{limit}".strip()
        
        # 清理多余空行
        while "\n\n" in sql:
            sql = sql.replace("\n\n", "\n")
        
        return sql + ";"
    
    def _security_check(self, sql: str) -> dict[str, Any]:
        """安全检查"""
        
        sql_upper = sql.upper()
        
        # 危险操作检查
        dangerous_patterns = [
            ("DROP", "禁止删除表操作"),
            ("DELETE", "禁止删除数据操作"),
            ("TRUNCATE", "禁止清空表操作"),
            ("ALTER", "禁止修改表结构操作"),
            ("CREATE", "禁止创建表操作"),
            ("INSERT", "禁止插入数据操作"),
            ("UPDATE", "禁止更新数据操作"),
            ("GRANT", "禁止授权操作"),
            ("REVOKE", "禁止撤销权限操作"),
            ("EXEC", "禁止执行存储过程"),
            ("EXECUTE", "禁止执行存储过程"),
            ("--", "禁止SQL注释注入"),
            ("/*", "禁止SQL注释注入"),
            ("*/", "禁止SQL注释注入"),
            ("UNION", "禁止UNION注入"),
            ("INTO OUTFILE", "禁止文件操作"),
            ("LOAD_FILE", "禁止文件读取"),
        ]
        
        for pattern, reason in dangerous_patterns:
            if pattern in sql_upper:
                return {
                    "safe": False,
                    "reason": reason,
                    "pattern": pattern
                }
        
        # 检查是否只包含SELECT
        if not sql_upper.strip().startswith("SELECT"):
            return {
                "safe": False,
                "reason": "只允许SELECT查询语句"
            }
        
        return {
            "safe": True,
            "reason": None
        }
    
    def _optimize_sql(self, sql: str, dialect: str) -> str:
        """SQL优化"""
        
        # 基本优化
        optimized = sql.strip()
        
        # 移除多余空格
        while "  " in optimized:
            optimized = optimized.replace("  ", " ")
        
        # 标准化关键字大小写
        keywords = ["SELECT", "FROM", "WHERE", "GROUP BY", "ORDER BY", "HAVING", "LIMIT", "JOIN", "ON", "AND", "OR", "AS"]
        for kw in keywords:
            optimized = optimized.replace(f" {kw.lower()} ", f" {kw} ")
            optimized = optimized.replace(f" {kw.title()} ", f" {kw} ")
        
        # 添加格式化
        if dialect == "postgresql":
            # PostgreSQL特定优化
            pass
        elif dialect == "mysql":
            # MySQL特定优化
            pass
        
        return optimized
    
    def _validate_sql(self, sql: str, dialect: str) -> dict[str, Any]:
        """验证SQL语法"""
        
        # 简单的语法验证
        errors = []
        warnings = []
        
        # 检查基本结构
        if "SELECT" not in sql.upper():
            errors.append("缺少SELECT子句")
        
        if "FROM" not in sql.upper():
            errors.append("缺少FROM子句")
        
        # 检查括号匹配
        if sql.count("(") != sql.count(")"):
            errors.append("括号不匹配")
        
        # 检查常见问题
        if "SELECT *" in sql.upper():
            warnings.append("使用SELECT *可能影响性能，建议明确指定字段")
        
        if "WHERE" not in sql.upper() and "LIMIT" not in sql.upper():
            warnings.append("缺少WHERE条件，可能返回大量数据")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def _explain_sql(self, sql: str) -> str:
        """解释SQL"""
        
        explanations = []
        sql_upper = sql.upper()
        
        if "SELECT" in sql_upper:
            # 提取SELECT部分
            select_part = sql_upper.split("FROM")[0].replace("SELECT", "").strip()
            explanations.append(f"查询字段: {select_part}")
        
        if "FROM" in sql_upper:
            from_part = sql_upper.split("FROM")[1].split("WHERE")[0].split("GROUP")[0].split("ORDER")[0].strip()
            explanations.append(f"数据来源: {from_part}")
        
        if "WHERE" in sql_upper:
            explanations.append("包含筛选条件")
        
        if "GROUP BY" in sql_upper:
            explanations.append("包含分组聚合")
        
        if "ORDER BY" in sql_upper:
            explanations.append("包含排序")
        
        if "LIMIT" in sql_upper:
            explanations.append("限制返回结果数量")
        
        return "; ".join(explanations) if explanations else "基本查询语句"