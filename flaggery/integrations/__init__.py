from flaggery.exceptions import FailedToLoadIntegration
from flaggery.utils import find_plugin


def find_integration_class(entity: str, integration: str):
    return find_plugin(
        group=f'flaggery.integrations.{entity}',
        name=integration,
        exc_factory_none=FailedToLoadIntegration.none_found,
        exc_factory_multi=FailedToLoadIntegration.multiple_found
    )


def load_integration(entity: str, integration: str, config: dict):
    return find_integration_class(entity, integration).from_conf(**config)
