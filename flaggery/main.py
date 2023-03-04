from typing import List

from flaggery.entities.flags import FlagsClient, Flag
from flaggery.entities.rollouts import RolloutsClient
from flaggery.utils import random_bool


def get_client_flags(client_id, rollouts_cli: RolloutsClient, flags_cli: FlagsClient) -> List[str]:
    flags = flags_cli.load_flags(client_id)
    for name, rollout in rollouts_cli.rollouts.items():
        if name not in flags or rollout.overrides(flags[name]):
            override_flag = Flag(
                name=name,
                scope='rollout',
                enabled=random_bool(rollout.proportion),
                rollout_revision=rollout.revision
            )
            flags[name] = override_flag
            flags_cli.insert_flag(client_id, override_flag)
    return [f.name for f in flags.values() if f.enabled]
