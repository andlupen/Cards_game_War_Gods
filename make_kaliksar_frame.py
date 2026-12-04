"""Рамка Каліксара, Пана Угод: з нейтральної бронзової — чорне дерево, багрянець сургучу й золото монет.
Пергамент, плашки, сувій, вишиванку, мана/атаку/щит не чіпає (маска з make_rare_frames).
Далі: python make_rare_frames.py kaliksar  і  python make_banner_frames.py kaliksar"""
import json, numpy as np
from PIL import Image
from make_rare_frames import mask_for, ramp
KAL = [(0, (12, 4, 4)), (.28, (58, 10, 12)), (.5, (128, 30, 26)), (.7, (196, 140, 58)), (.86, (240, 204, 120)), (1, (255, 244, 200))]
if __name__ == '__main__':
    z = json.load(open('frames/bronze.json')); im = Image.open('frames/bronze.png').convert('RGBA')
    a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
    lum = np.clip((rgb @ [.299, .587, .114] - .05) / .85, 0, 1)
    m = np.asarray(mask_for(z, im.size)).astype(float)[..., None] / 255
    new = np.clip(ramp(lum, KAL) * .9 + a[..., :3] * .1, 0, 255)
    out = a.copy(); out[..., :3] = a[..., :3] * (1 - m) + new * m
    Image.fromarray(out.astype('uint8'), 'RGBA').save('frames/kaliksar.png', optimize=True)
    json.dump(z, open('frames/kaliksar.json', 'w'))
    print('ok')
