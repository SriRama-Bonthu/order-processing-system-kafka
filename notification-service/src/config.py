import os


class Settings:
    service_name: str = os.getenv("SERVICE_NAME", "notification-service")
    app_port: int = int(os.getenv("APP_PORT", "8082"))

    mysql_host: str = os.getenv("MYSQL_HOST", "localhost")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_database: str = os.getenv("MYSQL_DATABASE", "orderdb")
    mysql_user: str = os.getenv("MYSQL_USER", "appuser")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "apppassword")

    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    order_created_topic: str = os.getenv("ORDER_CREATED_TOPIC", "order.created.v1")
    inventory_updated_topic: str = os.getenv("INVENTORY_UPDATED_TOPIC", "inventory.updated.v1")
    order_failed_topic: str = os.getenv("ORDER_FAILED_TOPIC", "order.failed.v1")
    notification_dlq_topic: str = os.getenv("NOTIFICATION_DLQ_TOPIC", "notification.dlq.v1")
    max_retries: int = int(os.getenv("CONSUMER_MAX_RETRIES", "3"))

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )


settings = Settings()
