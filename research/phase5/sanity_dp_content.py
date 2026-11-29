import sys
sys.argv=['x']
from pathlib import Path as _P; sys.path.insert(0, str(_P(__file__).resolve().parent))
import eval_deep_preset as e
import numpy as np
from PIL import Image
from lookmatch.simulate import simulate_settings
m=e.DeepPresetCPU(e.HERE/"models"/"dp_woPPL.pth.tar")
defaults={'ParametricHighlightSplit':75,'ParametricMidtoneSplit':50,'ParametricShadowSplit':25,'GrainSize':25,'GrainFrequency':50,'SharpenDetail':25,'SharpenRadius':1,'ColorNoiseReductionDetail':50,'ColorNoiseReductionSmoothness':50,'LuminanceNoiseReductionDetail':50}
big=lambda p:{k:round(v) for k,v in p.items() if abs(v-defaults.get(k,0))>=5}
looks={"warm_fade":{"Exposure2012":0.4,"Contrast2012":-30,"IncrementalTemperature":25,"IncrementalTint":10,"Saturation":-20,"SplitToningShadowHue":200,"SplitToningShadowSaturation":30},
 "punchy":{"Contrast2012":50,"Vibrance":40,"Shadows2012":-30,"Highlights2012":-40},
 "teal_orange":{"SplitToningShadowHue":190,"SplitToningShadowSaturation":40,"SplitToningHighlightHue":35,"SplitToningHighlightSaturation":35,"SaturationAdjustmentBlue":-30}}
tmp=e.HERE/"output"/"sanity"
for c in ["1.jpg","4.jpg"]:
    cp=e.DP_DIR/"data/content"/c; tgt=np.asarray(Image.open(cp).convert("RGB"))
    print(c, "identitas (ref=konten):", big(m.predict(cp,cp)[0]))
    for n,s in looks.items():
        rp=tmp/f"dp{c[0]}_{n}.jpg"; Image.fromarray((simulate_settings(tgt,s)*255).astype(np.uint8)).save(rp,quality=95)
        print(" ",n,"pred",big(m.predict(cp,rp)[0]))
