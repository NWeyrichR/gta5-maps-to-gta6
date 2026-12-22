"""Summarise PSO files: root schema and known schema/field names (joaat of candidate names)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from decode_pso import decode_bytes  # noqa: E402

CANDIDATES = """
CMapData CMapTypes CEntityDef CMloInstanceDef CBaseArchetypeDef CMloArchetypeDef CTimeArchetypeDef
CExtensionDef CBlockDesc CMloRoomDef CMloPortalDef CMloEntitySet CLODLight CDistantLODLight
CCompositeEntityType CTimeCycleModifier CCarGen CContainerLODDef CPhysicsDictionary rage__fwGrassInstanceListDef
name parent flags contentFlags streamingExtentsMin streamingExtentsMax entitiesExtentsMin entitiesExtentsMax
entities containerLods boxOccluders occludeModels physicsDictionaries instancedData timeCycleModifiers carGenerators
LODLightsSOA DistantLODLightsSOA block archetypeName guid position rotation scaleXY scaleZ parentIndex lodDist
childLodDist lodLevel numChildren priorityLevel extensions ambientOcclusionMultiplier artificialAmbientOcclusion tintValue
archetypes extensions compositeEntityTypes lodDist specialAttribute bbMin bbMax bsCentre bsRadius hdTextureDist
textureDictionary clipDictionary drawableDictionary physicsDictionary assetType assetName
""".split()


def joaat(text):
    h = 0
    for c in text.encode():
        h = (h + c) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


NAMES = {}
for n in CANDIDATES:
    NAMES[joaat(n)] = n
    NAMES.setdefault(joaat(n.lower()), n.lower())


def main():
    for path in sorted(Path(sys.argv[1]).glob("*.pso")):
        try:
            d = decode_bytes(path.read_bytes(), NAMES, path.name)
        except Exception as e:  # noqa: BLE001
            print(path.name, "FAIL", e)
            continue
        labels = [s.get("name") or s.get("hash") for s in (d["schemas"].values() if isinstance(d["schemas"], dict) else d["schemas"])]
        print(path.name, path.stat().st_size, "root_block", d["root_block"], "schemas:", labels[:12])
        if len(sys.argv) > 2:
            out = Path(sys.argv[2]) / (path.stem + ".json")
            out.write_text(json.dumps(d, indent=1), "utf-8")


if __name__ == "__main__":
    main()
