"""
后端API测试
"""

import pytest
from httpx import AsyncClient
from app.main import app


@pytest.fixture
async def client():
    """创建测试客户端"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


class TestHealthCheck:
    """健康检查测试"""
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, client: AsyncClient):
        """测试健康检查端点"""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestAuthAPI:
    """认证API测试"""
    
    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient):
        """测试登录成功"""
        response = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient):
        """测试登录失败"""
        response = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "wrong_password"}
        )
        assert response.status_code == 401


class TestQueryAPI:
    """查询API测试"""
    
    @pytest.mark.asyncio
    async def test_generate_sql(self, client: AsyncClient):
        """测试SQL生成"""
        # 先登录获取token
        login_response = await client.post(
            "/api/auth/login",
            json={"username": "analyst", "password": "analyst123"}
        )
        token = login_response.json()["access_token"]
        
        # 测试SQL生成
        response = await client.post(
            "/api/query/generate",
            json={"requirement": "查询本月销售额"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "sql" in data


class TestAuditAPI:
    """审核API测试"""
    
    @pytest.mark.asyncio
    async def test_get_pending_audits(self, client: AsyncClient):
        """测试获取待审核列表"""
        # 先登录获取token
        login_response = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # 测试获取待审核列表
        response = await client.get(
            "/api/audit/pending",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data


class TestPerformanceAPI:
    """绩效API测试"""
    
    @pytest.mark.asyncio
    async def test_get_performance_summary(self, client: AsyncClient):
        """测试获取绩效统计"""
        # 先登录获取token
        login_response = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # 测试获取绩效统计
        response = await client.get(
            "/api/performance/summary",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200


class TestDatasourceAPI:
    """数据源API测试"""
    
    @pytest.mark.asyncio
    async def test_list_datasources(self, client: AsyncClient):
        """测试获取数据源列表"""
        # 先登录获取token
        login_response = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"}
        )
        token = login_response.json()["access_token"]
        
        # 测试获取数据源列表
        response = await client.get(
            "/api/datasource/list",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "datasources" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])