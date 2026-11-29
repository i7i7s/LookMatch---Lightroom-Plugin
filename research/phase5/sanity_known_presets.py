import sys, json
sys.argv=['x']
from pathlib import Path as _P; sys.path.insert(0, str(_P(__file__).resolve().parent))
import eval_deep_preset as e
import numpy as np
from PIL import Image
m=e.DeepPresetCPU(e.HERE/"models"/"dp_woPPL.pth.tar")
dd=e.DP_DIR/"data"
defaults={'ParametricHighlightSplit':75,'ParametricMidtoneSplit':50,'ParametricShadowSplit':25,'GrainSize':25,'GrainFrequency':50,'SharpenDetail':25,'SharpenRadius':1,'ColorNoiseReductionDetail':50,'ColorNoiseReductionSmoothness':50,'LuminanceNoiseReductionDetail':50}
def big(p): return {k:round(v) for k,v in p.items() if abs(v-defaults.get(k,0))>=5}
print("== contoh bawaan repo ==")
for c in sorted((dd/"content").glob("*.jpg")):
    s=dd/"style"/c.name
    if s.exists():
        p,_,_=m.predict(c,s); print(c.name, big(p))
print("== recovery preset diketahui (konten sama) ==")
from lookmatch.simulate import simulate_settings
looks={
 "warm_fade":{"Exposure2012":0.4,"Contrast2012":-30,"Temperature":6500,"Tint":10,"Saturation":-20,"SplitToningShadowHue":200,"SplitToningShadowSaturation":30},
 "punchy":{"Contrast2012":50,"Vibrance":40,"Shadows2012":-30,"Highlights2012":-40},
 "teal_orange":{"SplitToningShadowHue":190,"SplitToningShadowSaturation":40,"SplitToningHighlightHue":35,"SplitToningHighlightSaturation":35,"SaturationAdjustmentBlue":-30},
}
tmp=e.HERE/"output"/"sanity"; tmp.mkdir(parents=True,exist_ok=True)
for pair in ["pair-01","pair-02"]:
    d=e.REPO/"tests/fixtures/pairs"/pair
    base=json.loads((d/"baseline.json").read_text(encoding="utf-8-sig"))
    tgt=np.asarray(Image.open(d/"target.jpg").convert("RGB"))
    for name,s in looks.items():
        out=(simulate_settings(tgt,s,baseline=base)*255).astype(np.uint8)
        rp=tmp/f"{pair}_{name}.jpg"; Image.fromarray(out).save(rp,quality=95)
        p,_,_=m.predict(d/"target.jpg", rp)
        print(pair,name,"truth",s,"\n   pred",big(p))
