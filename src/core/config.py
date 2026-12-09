# 读取环境变量
from pydantic_settings import BaseSettings
from functools import lru_cache
from langchain_openai import ChatOpenAI

class Settings(BaseSettings):
    APP_NAME: str = "medical-agent"
    APP_ENV: str = "dev"
    APP_DEBUG: bool = True

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "medical"
    DB_PASSWORD: str = "medical123"
    DB_NAME: str = "medical_db"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6380
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "knowledge-docs"
    MINIO_SECURE: bool = False

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "medical123"

    # 模型
    DASHSCOPE_API_KEY: str = ""
       # 聊天模型
    BASE_URL_CHAT: str = ""
    DEEPSEEK_API_KEY: str = ""
    deepseek_model: str = "deepseek-chat"
    CHAT_MODEL: str = "deepseek-chat"
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    VL_MODEL: str = "qwen-vl"

    # 向量模型（硅基流动 SiliconFlow，OpenAI 兼容接口）
    SILICONFLOW_API_KEY: str = ""
    SILICONFLOW_BASE_URL: str = "https://api.siliconflow.cn/v1"

    LOG_LEVEL: str = "DEBUG"
    LOG_DIR: str = "logs"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    # 指定环境变量文件
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

# 保存到内存缓存中。以后直接获取。
@lru_cache  # lru 把对象实例保存到内存中。这是一种单例的实现
def get_settings() -> Settings:
    return Settings()


@lru_cache  # 相同 temperature 复用同一模型实例（模型对象无状态，可安全共享）
def get_llm(temperature: float = 0.1) -> ChatOpenAI:
    """创建聊天模型实例（OpenAI 兼容接口）。

    通过 .env 中的 BASE_URL_CHAT / CHAT_MODEL / DASHSCOPE_API_KEY 配置，
    当前指向阿里云百炼 DashScope 的 Qwen（qwen-max）。
    如需切换到 DeepSeek 等其它 OpenAI 兼容服务，改 .env 三项即可。
    """
    settings = get_settings()
    return ChatOpenAI(
        model=settings.CHAT_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.BASE_URL_CHAT,
        temperature=temperature,
    )
