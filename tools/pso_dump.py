"""Print schemas (compact) and decoded root record of one PSO file."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from decode_pso import decode_bytes  # noqa: E402


def main():
    path = Path(sys.argv[1])
    d = decode_bytes(path.read_bytes(), {}, path.name)
    print("root_block", d["root_block"])
    for key, s in d["schemas"].items():
        fields = ", ".join(f"{f['offset']}:{f['name']}:{f['type']}" + (f"->{f['reference']}" if f["reference"] != "0x00000000" else "") for f in s["fields"])
        print(f"SCHEMA {key} stride={s['stride']} [{fields}]")
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
    text = json.dumps(d["blocks"], indent=1)
    print(text[:limit])


if __name__ == "__main__":
    main()
