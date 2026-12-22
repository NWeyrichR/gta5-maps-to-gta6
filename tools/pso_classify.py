"""Group PSO files by root schema and find entity-like schemas (vec3 + vec4 + hash32 fields)."""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from decode_pso import sections_of, Decoder  # noqa: E402


def main():
    folder = Path(sys.argv[1])
    roots = Counter()
    root_files = defaultdict(list)
    entity_like = Counter()
    entity_files = defaultdict(list)
    for path in sorted(folder.glob("*.pso")):
        try:
            sections, _ = sections_of(path.read_bytes())
            dec = Decoder(sections, {})
        except Exception:  # noqa: BLE001
            continue
        schemas = dec.schema_json()
        root_type = dec.blocks[dec.root - 1][0] if dec.root else None
        key = f"0x{root_type:08x}" if isinstance(root_type, int) else str(root_type)
        roots[key] += 1
        root_files[key].append((path.stat().st_size, path.name))
        for skey, s in schemas.items():
            types = Counter(f["type"] for f in s["fields"])
            if types["vector3_in_16"] >= 1 and types["vector4"] >= 1 and types["hash32"] >= 1 and types["float32"] >= 1:
                entity_like[(skey, s["stride"], len(s["fields"]))] += 1
                entity_files[skey].append((path.stat().st_size, path.name))
    print("== root block types (top 25)")
    for k, n in roots.most_common(25):
        files = sorted(root_files[k])
        print(n, k, "smallest:", files[0], "largest:", files[-1])
    print("== entity-like schemas")
    for (k, stride, nf), n in entity_like.most_common(20):
        files = sorted(entity_files[k])
        print(n, k, "stride", stride, "fields", nf, "smallest:", files[:3])


if __name__ == "__main__":
    main()
