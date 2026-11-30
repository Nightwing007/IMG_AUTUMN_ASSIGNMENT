import sys
from pathlib import Path

# protoc writes imports like `from forge.common.v1 import ...`, so the generated folder has to be on the path
sys.path.append(str(Path(__file__).parent / "generated"))
