import os
from dataclasses import field
from typing import Dict, Optional, Union

import yaml
from jinja2 import Template
from pydantic import parse_obj_as
from pydantic.dataclasses import dataclass


@dataclass
class Caching:
    expiry_sec: int
    cleanup_sec: int


@dataclass
class Integration:
    type: str
    config: Dict[str, Union[str, int, bool, float]] = field(default_factory=lambda: dict())
    caching: Union[Caching, bool] = False

    def __post_init__(self):
        for key, val in self.config.items():
            self.config[key] = Template(val).render(os.environ)


@dataclass
class CoordinatorConf:
    type: str = 'granular'
    integrations: Dict[str, Integration] = field(default_factory=lambda: dict())
    default_integration: Optional[Integration] = None
    default_caching: Optional[Caching] = None


@dataclass
class AppConf:
    coordinator: CoordinatorConf


class Loader:

    def __init__(self, datacls):
        self.datacls = datacls

    @classmethod
    def of(cls, datacls):
        return cls(datacls)

    def load_from_dict(self, d: dict):
        return parse_obj_as(self.datacls, d)

    def load_from_yaml(self, yaml_str: str):
        d = yaml.safe_load(yaml_str)
        return self.load_from_dict(d)

    def load_from_file(self, path: str, _format: str = 'yaml'):
        if method := {
            'yaml': self.load_from_yaml,
            'yml': self.load_from_yaml,
        }.get(_format.strip().lower()):
            with open(path, 'r') as f:
                return method(f.read())
        else:
            raise NotImplementedError(f"No loader method for format {_format}")
