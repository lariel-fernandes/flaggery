from pydantic import BaseSettings


class AppEnvironment(BaseSettings):
    config_file: str
    admin_mode: bool = False

    class Config:
        env_prefix = "flaggery_"
