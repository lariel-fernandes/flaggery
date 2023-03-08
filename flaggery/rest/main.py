from flaggery.config import Loader, AppConf
from flaggery.coordinators import load_coordinator
from flaggery.rest import create_app
from flaggery.rest.env import AppEnvironment

env = AppEnvironment()

config: AppConf = Loader \
    .of(AppConf) \
    .load_from_file(env.config_file)

app = create_app(
    coo=load_coordinator(config.coordinator),
    admin_mode=env.admin_mode
)
