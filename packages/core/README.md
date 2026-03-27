# WenSightBI Core

核心包，提供Skill抽象层、连接器基类、框架适配器和Agent引擎。

## 安装

```bash
pip install wensight-bi-core
```

## 功能模块

### Skill抽象层

```python
from wensight_bi_core.skill.base import BaseSkill, SkillMetadata, SkillResult
from wensight_bi_core.skill.registry import SkillRegistry
from wensight_bi_core.skill.executor import SkillExecutor
```

### 连接器

```python
from wensight_bi_core.connector.base import BaseConnector, ConnectorConfig
from wensight_bi_core.connector.manager import ConnectorManager
```

### 框架适配器

```python
from wensight_bi_core.adapters.openai import OpenAIAdapter
from wensight_bi_core.adapters.langchain import LangChainAdapter
from wensight_bi_core.adapters.llamaindex import LlamaIndexAdapter
```

### Agent引擎

```python
from wensight_bi_core.harness.engine import AgentEngine
```

### 数据仓库引擎

```python
from wensight_bi_core.warehouse import WarehouseEngine, MetadataManager, ETLScheduler
```