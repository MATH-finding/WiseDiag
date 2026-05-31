from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HuiZhen-AI Backend"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    cors_allowed_origins: list[str] = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5174",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5176",
        "http://localhost:5176",
        "http://127.0.0.1:5177",
        "http://localhost:5177",
    ]
    database_url: str
    database_echo: bool = False
    patients_seed_on_startup: bool = True
    knowledge_seed_on_startup: bool = True
    auth_seed_on_startup: bool = True
    database_init_schema_on_startup: bool = False
    llm_provider: str = "deepseek"
    llm_enabled: bool = False
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com"
    llm_chat_model: str = "deepseek-chat"
    llm_timeout_seconds: int = 60
    redis_url: str = "redis://127.0.0.1:6379/0"
    rag_top_k: int = 3
    embedding_model_name: str = (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    embedding_encode_batch_size: int = 32
    jwt_secret_key: str = "change-me-in-env-at-least-32-bytes-long"
    jwt_algorithm: str = "HS256"
    jwt_access_token_ttl_minutes: int = 30
    jwt_refresh_token_ttl_days: int = 7
    jwt_issuer: str = "huizhen-ai-backend"
    jwt_audience: str = "huizhen-ai-frontend"
    auth_bootstrap_admin_username: str = "admin"
    auth_bootstrap_admin_password: str = "admin123456"
    auth_bootstrap_admin_display_name: str = "系统管理员"
    auth_bootstrap_admin_department: str = "平台管理"
    auth_bootstrap_admin_title: str = "管理员"
    email_enabled: bool = False
    email_smtp_host: str = ""
    email_smtp_port: int = 587
    email_smtp_username: str = ""
    email_smtp_password: str = ""
    email_smtp_use_tls: bool = True
    email_smtp_use_ssl: bool = False
    email_from_address: str = ""
    email_from_name: str = "慧诊AI"

    # Rate limiting (in-memory, per-process)
    # Set to 0 to disable a specific limit
    rate_limit_login_per_ip: int = 10  # login attempts per IP per minute
    rate_limit_rag_query_per_user: int = 30  # RAG queries per user per minute
    rate_limit_diagnostic_card_per_user: int = (
        10  # card generations per user per minute
    )
    rate_limit_document_import_per_user: int = 5  # imports per user per 10 minutes
    rate_limit_default_per_ip: int = 60  # generic API calls per IP per minute


settings = Settings()
