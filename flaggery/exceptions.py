from datetime import datetime


class ConfigurationError(Exception):
    pass


class FailedToLoadIntegration(Exception):

    @classmethod
    def none_found(cls, plugin_group: str, plugin_name: str):
        return cls(f"No plugins found with name '{plugin_name}' in scope '{plugin_group}'")

    @classmethod
    def multiple_found(cls, plugin_group: str, plugin_name: str):
        return cls(f"Multiple plugins found with name '{plugin_name}' in scope '{plugin_group}'")



class GroupExists(Exception):
    def __init__(self, group_name: str):
        super().__init__(group_name)


class GroupNotFound(Exception):
    def __init__(self, group_name: str):
        super().__init__(f"No account group named '{group_name}'")


class FailedToAddBucket(Exception):
    pass


class BucketNotFound(Exception):
    def __init__(self, bucket_id: int):
        super().__init__(bucket_id)


class AbTestNotFound(Exception):

    @classmethod
    def by_id(cls, test_id: int):
        return cls(f"No ab-test for id {test_id}")

    @classmethod
    def by_flag(cls, flag_name: str):
        return cls(f"No ab-test for flag {flag_name}")


class AbTestExists(Exception):

    @classmethod
    def for_requested_abtest(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot create ab-test on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )

    @classmethod
    def for_requested_rollout(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot create rollout on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )

    @classmethod
    def for_requested_rollout_increase(cls, flag_name: str, test_id: int, test_name: str, deadline: datetime):
        return cls(
            f"Cannot increase rollout on flag '{flag_name}', "
            f"already used in ab-test '{test_name}' (id={test_id}) "
            f"until {deadline.isoformat()}"
        )


class AccountNotFound(Exception):
    def __init__(self, acc_id: int):
        super().__init__(acc_id)


class AccountExists(Exception):
    def __init__(self, acc_id: int):
        super().__init__(acc_id)


class RolloutNotFound(Exception):
    def __init__(self, flag_name: str):
        super().__init__(f"No rollout for flag {flag_name}")


class RolloutExists(Exception):

    @classmethod
    def for_requested_abtest(cls, flag_name: str, proportion: float):
        return cls(
            f"Cannot create ab-test on flag '{flag_name}', already rolled-out at {round(proportion * 100)}%"
        )

    @classmethod
    def for_requested_rollout(cls, flag_name: str, proportion: float):
        return cls(
            f"Cannot create new rollout on flag '{flag_name}', already rolled-out at {round(proportion * 100)}%"
        )
