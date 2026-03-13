import os


class Settings:
    service_name: str = os.getenv("SERVICE_NAME", "order-service")
    app_port: int = int(os.getenv("APP_PORT", "8080"))

    mysql_host: str = os.getenv("MYSQL_HOST", "localhost")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_database: str = os.getenv("MYSQL_DATABASE", "orderdb")
    mysql_user: str = os.getenv("MYSQL_USER", "appuser")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "apppassword")

    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    order_created_topic: str = os.getenv("ORDER_CREATED_TOPIC", "order.created.v1")
    outbox_poll_interval_seconds: int = int(os.getenv("OUTBOX_POLL_INTERVAL_SECONDS", "2"))

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )


settings = Settings()
