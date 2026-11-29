import sys, json
from pathlib import Path
repo=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo/"engine"))
from lookmatch.preset import write_xmp_preset
src=repo/"research/phase5/output/presets"; out=repo/"research/phase5/output/lightroom_presets"; out.mkdir(exist_ok=True)
for i in range(1,6):
    d=json.loads((src/f"real__pair-0{i}.json").read_text())
    for tag,key in (("DeepPreset","deep_preset_mapped_final"),("v1.0","v1_opt_final")):
        p,dropped=write_xmp_preset(settings=d[key], name=f"5A pair-0{i} {tag}", out_path=str(out/f"5A_pair-0{i}_{tag}.xmp"), group="LookMatch 5A", force=True)
        print(p.name, "dropped:", dropped)
