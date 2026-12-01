"""Compatibility stub for the retired mining component."""


class MiningDisabledError(RuntimeError):
    """Raised when a legacy caller tries to start the retired miner."""


class NexusController:
    """Fail closed instead of opening a pool connection or consuming compute."""

    def __init__(self, *args, **kwargs) -> None:
        raise MiningDisabledError(
            "The mining engine is retired and is not part of the supported STARLITE assistant."
        )
