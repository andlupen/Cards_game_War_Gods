"""Готує рамку: прозоре вікно ілюстрації та кути, автоматично знаходить зони."""
import sys, json
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

def flood(src, seed, thresh):
    im = src.copy(); ImageDraw.floodfill(im, seed, (255, 0, 255), thresh=thresh)
    a = np.array(im); m = (a[:, :, 0] == 255) & (a[:, :, 1] == 0) & (a[:, :, 2] == 255)
    ys, xs = np.where(m)
    return m, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))

def prep(path, out_png, out_json):
    src = Image.open(path).convert('RGB'); W, H = src.size
    a = np.array(src).astype(int)
    # вікно: сірий блок у центрі верхньої половини
    win, art = flood(src, (W // 2, int(H * .36)), 18)
    # кристал: найбільш синій піксель у лівому верхньому куті
    blue = (a[:, :, 2] - a[:, :, 0])[:int(H * .25), :int(W * .3)]
    by, bx = np.unravel_index(np.argmax(blue), blue.shape)
    _, gb = flood(src, (int(bx), int(by)), 70)
    gem = ((gb[0] + gb[2]) // 2, (gb[1] + gb[3]) // 2)
    # стрічка: світлий пергамент правіше кристала на висоті кристала
    _, bn = flood(src, (W // 2, gem[1] - int(H * .005)), 45)
    # текстове поле
    _, tx = flood(src, (W // 2, int(H * .72)), 45)
    # панель типу: темна смуга між вікном і текстом
    mid = (art[3] + tx[1]) // 2
    # щит: найчервоніший у правому нижньому куті
    red = (a[:, :, 0] - a[:, :, 1])[int(H * .82):, int(W * .7):]
    ry, rx = np.unravel_index(np.argmax(red), red.shape)
    _, sh = flood(src, (int(rx + W * .7), int(ry + H * .82)), 70)
    # круг атаки: ліва нижня частина — центр як дзеркало щита по x
    atk = (W - (sh[0] + sh[2]) // 2, (sh[1] + sh[3]) // 2 + int(H * .008))
    win_mask = Image.fromarray((win * 255).astype('uint8')).filter(ImageFilter.MaxFilter(7))
    alpha = np.array(win_mask) == 0
    for s in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)]:
        if sum(src.getpixel(s)) > 600:
            m, _ = flood(src, s, 40); alpha &= ~m
    rgba = np.dstack([np.array(src), np.where(alpha, 255, 0).astype('uint8')])
    img = Image.fromarray(rgba.astype('uint8'), 'RGBA')
    img.resize((1300, round(1300 * H / W)), Image.LANCZOS).save(out_png, optimize=True)
    z = dict(W=W, H=H, art=art, gem=gem, banner=(max(bn[0], gb[2] + 10), min(bn[2], int(W * .86)), (bn[1] + bn[3]) // 2),
             typebar=(int(W * .17), int(W * .83), mid), text=(tx[0] + 40, tx[1] + 25, tx[2] - 40, min(tx[3], sh[1]) - 10),
             atk=atk, shield=((sh[0] + sh[2]) // 2, (sh[1] + sh[3]) // 2), foot=int(H * .99))
    json.dump(z, open(out_json, 'w'))
    print(out_png, z)

if __name__ == '__main__':
    prep(sys.argv[1], sys.argv[2], sys.argv[3])
