from importlib.metadata import entry_points

from flaggery.exceptions import FailedToLoadIntegration


def find_integration_class(entity: str, integration: str):
    plugin_group = f'flaggery.integrations.{entity}'
    found = entry_points(group=plugin_group, name=integration)
    if len(found) == 0:
        raise FailedToLoadIntegration.none_found(plugin_group, integration)
    if len(found) > 1:
        raise FailedToLoadIntegration.multiple_found(plugin_group, integration)
    return found[0].load()


def load_integration(entity: str, integration: str, config: dict):
    return find_integration_class(entity, integration).from_conf(**config)
