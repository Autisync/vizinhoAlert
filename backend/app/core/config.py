import logging
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


log = logging.getLogger("vizinhoalert")

# The placeholders shipped in .env.example and in this file. A production server
# must never run with these: anyone could sign tokens for any device.
DEFAULT_JWT_SECRET = "your-super-secret-jwt-key-min-32-chars"
DEFAULT_DEVICE_PEPPER = "change-this-device-pepper-in-production"
DEFAULT_VEHICLE_PEPPER = "change-this-vehicle-pepper-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/vizinhoalert"

    # JWT
    JWT_SECRET_KEY: str = DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # Hash peppers (device / vehicle id hashing). Changing them later orphans every
    # registered device and vehicle, so set them once and keep them.
    DEVICE_HASH_PEPPER: str = DEFAULT_DEVICE_PEPPER
    VEHICLE_HASH_PEPPER: str = DEFAULT_VEHICLE_PEPPER

    # Rate limiting and anti-abuse
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_ALERTS_PER_HOUR: int = 10  # alerts one device may send in an hour
    ALERT_COOLDOWN_MINUTES: int = 15  # one device, one vehicle: at most one alert per window
    # CF-Connecting-IP / X-Forwarded-For are only believed when the request comes
    # from one of these networks (the local tunnel or reverse proxy). A client that
    # reaches the API directly cannot fake its IP to dodge the rate limits.
    TRUSTED_PROXIES: str = "127.0.0.0/8,::1/128,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"

    # Background cleanup (expired alerts, abuse metrics, rate limit rows)
    CLEANUP_INTERVAL_MINUTES: int = 60

    # Expo push: optional access token, only needed if "enhanced push security" is on
    # in the Expo project settings.
    EXPO_ACCESS_TOKEN: str = ""

    # Backup email when no push can be sent. Off while SMTP_HOST or SMTP_FROM is empty.
    # Port 465 uses TLS from the start; any other port must support STARTTLS.
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    # Turns on /admin (stickers). One password for the team, at least 16 characters.
    ADMIN_PASSWORD: str = ""

    # Shown on /privacy: who is legally responsible and where to write to them.
    PRIVACY_CONTROLLER: str = (
        "MAHELDOM CONSULTING, LDA. (Autisync), NIF 5003472418, Edifício do Shopping Jardim do Patriota, "
        "Rua Lar do Patriota, Bairro Patriota, Talatona, Luanda, Angola"
    )
    PRIVACY_EMAIL: str = "info@autisync.com"

    # QR Code
    QR_CODE_BASE_URL: str = "https://vizinhoalert.eu/vehicle"

    # Application
    APP_ENV: str = "development"
    DEBUG: bool = False
    ALLOWED_ORIGINS: str = "https://vizinhoalert.eu,https://www.vizinhoalert.eu,http://localhost:3000,http://localhost:19006,http://localhost:8081"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in ("production", "prod")

    def check_production_safety(self) -> None:
        """Refuse to start a production server with a forgeable JWT secret."""
        if not self.is_production:
            return
        if self.JWT_SECRET_KEY == DEFAULT_JWT_SECRET or len(self.JWT_SECRET_KEY) < 32:
            raise RuntimeError(
                "JWT_SECRET_KEY is the example value or shorter than 32 characters. "
                "Set a long random value in the server's .env (python -c \"import secrets;print(secrets.token_urlsafe(48))\")."
            )
        if self.DEVICE_HASH_PEPPER == DEFAULT_DEVICE_PEPPER or self.VEHICLE_HASH_PEPPER == DEFAULT_VEHICLE_PEPPER:
            # Not fatal: a server already running with these would lose every device and
            # vehicle if they changed. New deployments should set their own.
            log.warning("DEVICE_HASH_PEPPER / VEHICLE_HASH_PEPPER are the example values. "
                        "Set your own before the first device registers; never change them afterwards.")
        if self.ADMIN_PASSWORD and len(self.ADMIN_PASSWORD) < 16:
            log.warning("ADMIN_PASSWORD is shorter than 16 characters: /admin stays off.")
        if self.DEBUG:
            log.warning("DEBUG is on in production: error details and /docs are public.")


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
