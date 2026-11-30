from pathlib import Path

import grpc_tools
from grpc_tools import protoc

service_root = Path(__file__).resolve().parent.parent
proto_root = service_root.parent.parent / "contracts" / "proto"
output_directory = service_root / "src" / "forge_tracker" / "generated"
well_known_types_directory = Path(grpc_tools.__file__).parent / "_proto"

PACKAGES_TRACKER_NEEDS = ["common", "identity", "tracker", "chat", "events"]


def generate() -> None:
    output_directory.mkdir(parents=True, exist_ok=True)
    proto_files = []
    for package_name in PACKAGES_TRACKER_NEEDS:
        proto_files.extend(str(path) for path in (proto_root / "forge" / package_name).rglob("*.proto"))

    exit_code = protoc.main(
        [
            "grpc_tools.protoc",
            f"-I{proto_root}",
            f"-I{well_known_types_directory}",
            f"--python_out={output_directory}",
            f"--grpc_python_out={output_directory}",
            f"--pyi_out={output_directory}",
            *proto_files,
        ]
    )
    if exit_code != 0:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    generate()
