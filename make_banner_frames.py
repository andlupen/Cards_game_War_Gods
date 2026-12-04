"""Рамка карти-Знамена (доповнення «Пробудження Знамен»): та сама рамка бога, але темне тло орнаменту
стає тканиною стяга кольору бога (з плетінням), а світлі металеві обводи лишаються рідними.
Вихід: frames/<бог>_zn.png (+ .json). Древко з навершями й китиці домальовує design2.banner_dress."""
import json, numpy as np
from PIL import Image
from make_rare_frames import mask_for, ramp
CLOTH = {   # темна → основна → світла тканина
    'yasna':  [(0, (40, 6, 8)), (.35, (128, 20, 26)), (.7, (196, 58, 52)), (1, (240, 150, 120))],    # багрянець
    'morana': [(0, (6, 14, 26)), (.35, (22, 52, 86)), (.7, (70, 118, 160)), (1, (176, 210, 236))],   # крижана синь
    'vovkun': [(0, (6, 20, 8)), (.35, (26, 74, 32)), (.7, (68, 130, 58)), (1, (170, 210, 130))],    # лісова зелень
    'zoryan': [(0, (14, 6, 34)), (.35, (52, 28, 118)), (.7, (104, 74, 186)), (1, (196, 176, 250))], # нічний фіолет
    'kaliksar': [(0, (8, 6, 4)), (.35, (30, 22, 14)), (.7, (90, 64, 26)), (1, (210, 170, 90))],  # чорне золото
    'bronze': [(0, (30, 12, 6)), (.35, (96, 36, 20)), (.7, (150, 74, 40)), (1, (220, 170, 120))],   # бурштин-бордо
}
if __name__ == '__main__':
    import sys
    for g, stops in CLOTH.items():
        if sys.argv[1:] and g not in sys.argv[1:]:
            continue
        z = json.load(open(f'frames/{g}.json')); im = Image.open(f'frames/{g}.png').convert('RGBA')
        a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
        lum = rgb @ [.299, .587, .114]
        sat = rgb.max(-1) - rgb.min(-1)
        H, W = lum.shape; yy, xx = np.mgrid[0:H, 0:W]
        weave = (np.sin(xx * 1.9) * np.sin(yy * 1.9)) * .035 + (np.sin((xx + yy) * .21)) * .02   # плетіння й складки
        cloth = ramp(np.clip(lum * 1.25 + weave, 0, 1), stops)
        metal = np.clip((lum - .42) / .22, 0, 1) * np.clip((sat - .08) / .12, 0, 1)   # золоті/срібні обводи — лишити
        metal = np.maximum(metal, np.clip((lum - .62) / .15, 0, 1))
        m = np.asarray(mask_for(z, im.size)).astype(float) / 255
        k = (m * (1 - metal))[..., None]
        out = a.copy(); out[..., :3] = a[..., :3] * (1 - k) + cloth * k
        Image.fromarray(out.astype('uint8'), 'RGBA').save(f'frames/{g}_zn.png', optimize=True)
        json.dump(z, open(f'frames/{g}_zn.json', 'w'))
    print('ok')
