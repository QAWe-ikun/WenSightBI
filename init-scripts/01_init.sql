-- WenSightBI 数据库初始化脚本
-- PostgreSQL

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'analyst',
    department VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 数据源表
CREATE TABLE IF NOT EXISTS datasources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,
    description TEXT,
    config JSONB,
    schema_info JSONB,
    is_active BOOLEAN DEFAULT TRUE,
    created_by INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 审核记录表
CREATE TABLE IF NOT EXISTS audit_records (
    id SERIAL PRIMARY KEY,
    audit_type VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    applicant_id INTEGER NOT NULL REFERENCES users(id),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    request_data JSONB,
    auditor_id INTEGER REFERENCES users(id),
    audit_comment TEXT,
    audit_at TIMESTAMP,
    performance_points INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 绩效记录表
CREATE TABLE IF NOT EXISTS performance_records (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    total_audits INTEGER DEFAULT 0,
    approved_audits INTEGER DEFAULT 0,
    rejected_audits INTEGER DEFAULT 0,
    avg_response_time INTEGER DEFAULT 0,
    performance_score INTEGER DEFAULT 0,
    period VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 查询历史表
CREATE TABLE IF NOT EXISTS query_histories (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    datasource_id INTEGER REFERENCES datasources(id),
    natural_query TEXT,
    sql_query TEXT,
    query_result JSONB,
    execution_time INTEGER,
    rows_affected INTEGER,
    status VARCHAR(20),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Skill注册表
CREATE TABLE IF NOT EXISTS skill_registry (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    category VARCHAR(50),
    version VARCHAR(20),
    config JSONB,
    is_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Agent会话表
CREATE TABLE IF NOT EXISTS agent_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    session_id VARCHAR(100) UNIQUE NOT NULL,
    messages JSONB,
    context JSONB,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ETL作业记录表
CREATE TABLE IF NOT EXISTS etl_job_records (
    id SERIAL PRIMARY KEY,
    job_id VARCHAR(100) NOT NULL,
    job_name VARCHAR(200),
    status VARCHAR(20),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    duration INTEGER,
    records_processed INTEGER DEFAULT 0,
    error_message TEXT,
    logs JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 元数据表
CREATE TABLE IF NOT EXISTS metadata_tables (
    id SERIAL PRIMARY KEY,
    schema_name VARCHAR(100) DEFAULT 'public',
    table_name VARCHAR(100) NOT NULL,
    display_name VARCHAR(200),
    description TEXT,
    table_type VARCHAR(20),
    columns JSONB,
    primary_key JSONB,
    foreign_keys JSONB,
    tags JSONB,
    owner VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 指标定义表
CREATE TABLE IF NOT EXISTS metric_definitions (
    id SERIAL PRIMARY KEY,
    metric_id VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    display_name VARCHAR(200),
    description TEXT,
    metric_type VARCHAR(20),
    calculation TEXT,
    dimensions JSONB,
    filters JSONB,
    data_source VARCHAR(200),
    owner VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_audit_records_status ON audit_records(status);
CREATE INDEX idx_audit_records_type ON audit_records(audit_type);
CREATE INDEX idx_audit_records_applicant ON audit_records(applicant_id);
CREATE INDEX idx_audit_records_auditor ON audit_records(auditor_id);
CREATE INDEX idx_query_histories_user ON query_histories(user_id);
CREATE INDEX idx_query_histories_created ON query_histories(created_at);
CREATE INDEX idx_performance_records_user ON performance_records(user_id);
CREATE INDEX idx_performance_records_period ON performance_records(period);

-- 插入默认管理员账户
INSERT INTO users (username, email, hashed_password, role, department, is_active)
VALUES (
    'admin',
    'admin@wensight.bi',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qVh.N9NJ.KQXCK',  -- password: admin123
    'it',
    'IT部门',
    TRUE
) ON CONFLICT (username) DO NOTHING;

-- 插入默认测试用户
INSERT INTO users (username, email, hashed_password, role, department, is_active) VALUES
('manager', 'manager@wensight.bi', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qVh.N9NJ.KQXCK', 'manager', '销售部', TRUE),
('analyst', 'analyst@wensight.bi', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qVh.N9NJ.KQXCK', 'analyst', '数据分析部', TRUE),
('executive', 'executive@wensight.bi', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qVh.N9NJ.KQXCK', 'executive', '管理层', TRUE),
('supervisor', 'supervisor@wensight.bi', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qVh.N9NJ.KQXCK', 'supervisor', '运营部', TRUE)
ON CONFLICT (username) DO NOTHING;

-- 插入默认Skills
INSERT INTO skill_registry (name, description, category, version, is_enabled) VALUES
('requirement_parser', '需求理解与分析Skill', 'requirement', '1.0.0', TRUE),
('datasource_explorer', '数据源探索Skill', 'datasource', '1.0.0', TRUE),
('modeling_designer', '建模设计Skill', 'modeling', '1.0.0', TRUE),
('etl_generator', 'ETL生成Skill', 'etl', '1.0.0', TRUE),
('visualization_generator', '可视化生成Skill', 'visualization', '1.0.0', TRUE),
('sql_generator', 'SQL生成Skill', 'query', '1.0.0', TRUE)
ON CONFLICT (name) DO NOTHING;

-- 插入示例数据源
INSERT INTO datasources (name, type, description, config, is_active) VALUES
('主数据库', 'postgresql', '主业务数据库', '{"host": "postgres", "port": 5432, "database": "wensight_bi"}', TRUE),
('分析数据库', 'clickhouse', 'OLAP分析数据库', '{"host": "clickhouse", "port": 8123, "database": "wensight_bi"}', TRUE)
ON CONFLICT DO NOTHING;

-- 创建更新时间触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为需要的表创建触发器
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_datasources_updated_at BEFORE UPDATE ON datasources FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_audit_records_updated_at BEFORE UPDATE ON audit_records FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_performance_records_updated_at BEFORE UPDATE ON performance_records FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_skill_registry_updated_at BEFORE UPDATE ON skill_registry FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_agent_sessions_updated_at BEFORE UPDATE ON agent_sessions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_metadata_tables_updated_at BEFORE UPDATE ON metadata_tables FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_metric_definitions_updated_at BEFORE UPDATE ON metric_definitions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();