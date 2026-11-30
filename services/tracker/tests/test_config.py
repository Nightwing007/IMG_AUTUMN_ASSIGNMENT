from forge_tracker.config import load_settings


def test_default_grpc_port_is_50052() -> None:
    assert load_settings().grpc_port == 50052
