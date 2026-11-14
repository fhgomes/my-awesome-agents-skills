#!/usr/bin/env python3
"""Face metric: how closely the face in a generated image matches the canonical face.

OpenCV YuNet (detector) + OpenCV SFace (recognizer), cosine similarity between the two faces.
For SFace, 0.363 is the "same person" threshold (the value used in OpenCV's official sample).

Usage:
  python face_similarity.py setup
      Downloads any missing model and verifies each SHA-256. Safe to run any number of times.
  python face_similarity.py check
      Verifies only. Exits with code 1 if a model is missing or a hash does not match.
  python face_similarity.py measure --ref FACE.jpg [--ref OTHER.png] IMG [IMG ...]
                                    [--json OUT.json] [--grid OUT.jpg]
      Scores every image against every --ref (the first one is the primary). Downloads the models
      if they are missing.

Where the models live: $FACE_MODELS_DIR, or ~/.cache/opencv-face (outside any repository and any
temporary folder, so they survive across checkouts, worktrees and sessions).

Requirements: opencv-python 4.8 or newer, numpy, Pillow.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

THRESHOLD = 0.363          # SFace, cosine: at or above this it is the same person
DET_SCORE = 0.7            # minimum YuNet confidence
SMALL_FACE_PX = 64         # below this width the score is not reliable

ZOO = 'https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models'
MODELS = {
    'yunet': {
        'file': 'face_detection_yunet_2023mar.onnx',
        'url': f'{ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx',
        'sha256': '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4',
        'size': 232589,
        'license': 'MIT',
    },
    'sface': {
        'file': 'face_recognition_sface_2021dec.onnx',
        'url': f'{ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx',
        'sha256': '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79',
        'size': 38696353,
        'license': 'Apache-2.0',
    },
}

README = """OpenCV face models (opencv_zoo), downloaded by face_similarity.py setup.
DO NOT DELETE: the face metric of the consistent-visual-generation skill depends on them.

face_detection_yunet_2023mar.onnx   YuNet detector, MIT license
face_recognition_sface_2021dec.onnx SFace recognizer, Apache-2.0 license

Source: https://github.com/opencv/opencv_zoo (folders models/face_detection_yunet and
models/face_recognition_sface). If they go missing, run again:  python face_similarity.py setup
"""


def models_dir() -> Path:
    return Path(os.environ.get('FACE_MODELS_DIR') or Path.home() / '.cache' / 'opencv-face')


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def model_status(key: str) -> str:
    m = MODELS[key]
    p = models_dir() / m['file']
    if not p.exists():
        return 'missing'
    if p.stat().st_size != m['size'] or sha256(p) != m['sha256']:
        return 'hash mismatch'
    return 'ok'


def download(key: str) -> None:
    m = MODELS[key]
    dest = models_dir() / m['file']
    part = dest.with_suffix('.part')
    print(f'downloading {m["file"]} ({m["size"] / 1e6:.1f} MB) from {m["url"]}', file=sys.stderr)
    req = urllib.request.Request(m['url'], headers={'User-Agent': 'face-similarity-setup'})
    with urllib.request.urlopen(req, timeout=120) as r, open(part, 'wb') as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    got = sha256(part)
    if got != m['sha256']:
        part.unlink()
        raise SystemExit(f'SHA-256 of {m["file"]} does not match: expected {m["sha256"]}, got {got}. '
                         'Nothing was installed. Check the source in opencv_zoo before changing the hash.')
    os.replace(part, dest)


def setup() -> int:
    d = models_dir()
    d.mkdir(parents=True, exist_ok=True)
    for key in MODELS:
        status = model_status(key)
        if status != 'ok':
            if status == 'hash mismatch':
                print(f'{MODELS[key]["file"]}: hash mismatch, downloading again', file=sys.stderr)
            download(key)
    (d / 'README.txt').write_text(README, encoding='utf-8')
    return check()


def check() -> int:
    d = models_dir()
    bad = 0
    print(f'folder: {d}')
    for key, m in MODELS.items():
        status = model_status(key)
        bad += status != 'ok'
        print(f'  {status:15} {m["file"]}  ({m["license"]})')
    if bad:
        print('run: python face_similarity.py setup')
    return 1 if bad else 0


def check_quiet() -> int:
    return 1 if any(model_status(k) != 'ok' for k in MODELS) else 0


def load_bgr(path: str):
    """Reads honoring EXIF orientation and accepting non-ASCII paths (cv2.imread does not)."""
    import numpy as np
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        rgb = ImageOps.exif_transpose(im).convert('RGB')
    return np.ascontiguousarray(np.asarray(rgb)[:, :, ::-1])


def measure(refs, images, json_out=None, grid_out=None) -> int:
    os.environ.setdefault('OPENCV_LOG_LEVEL', 'ERROR')   # OpenCV 5 warns about "targets" for each model
    import cv2
    if any(model_status(k) == 'missing' for k in MODELS):
        setup()
    if check_quiet() != 0:
        raise SystemExit('invalid models; run: python face_similarity.py setup')
    d = models_dir()
    det = cv2.FaceDetectorYN.create(str(d / MODELS['yunet']['file']), '', (320, 320), DET_SCORE)
    rec = cv2.FaceRecognizerSF.create(str(d / MODELS['sface']['file']), '')
    cosine = getattr(cv2, 'FaceRecognizerSF_FR_COSINE', 0)

    def analyze(path):
        im = load_bgr(path)
        h, w = im.shape[:2]
        det.setInputSize((w, h))
        _, faces = det.detect(im)
        if faces is None or len(faces) == 0:
            return None
        f = max(faces, key=lambda r: r[2] * r[3])   # the largest face
        feat = rec.feature(rec.alignCrop(im, f))
        x, y, fw, fh = (float(v) for v in f[:4])
        m = 0.45 * fw
        box = (int(max(0, x - m)), int(max(0, y - m)), int(min(w, x + fw + m)), int(min(h, y + fh + m)))
        return {'feat': feat, 'faces': len(faces), 'face_px': round(fw), 'det_score': round(float(f[14]), 3),
                'crop': im[box[1]:box[3], box[0]:box[2]]}

    ref_feats = []
    for r in refs:
        a = analyze(r)
        if a is None:
            raise SystemExit(f'no face in reference {r}')
        ref_feats.append((Path(r).stem, a['feat']))

    rows = []
    for p in images:
        a = analyze(p)
        row = {'image': p, 'faces': 0, 'face_px': None, 'det_score': None, 'similarity': {},
               'same_identity': None, 'notes': []}
        if a is None:
            row['notes'].append('no face detected')
        else:
            row.update(faces=a['faces'], face_px=a['face_px'], det_score=a['det_score'])
            for name, feat in ref_feats:
                row['similarity'][name] = round(float(rec.match(feat, a['feat'], cosine)), 3)
            row['same_identity'] = row['similarity'][ref_feats[0][0]] >= THRESHOLD
            if a['face_px'] < SMALL_FACE_PX:
                row['notes'].append(f'small face ({a["face_px"]} px): score not reliable')
            if a['faces'] > 1:
                row['notes'].append(f'{a["faces"]} faces; scored the largest')
        row['_crop'] = None if a is None else a['crop']
        rows.append(row)

    main_ref = ref_feats[0][0]
    print(f'primary reference: {main_ref}  (same person >= {THRESHOLD})')
    for row in rows:
        s = row['similarity']
        score = ' | '.join(f'{k} {v:.3f}' for k, v in s.items()) if s else 'no face'
        flag = '' if row['same_identity'] is None else ('  ok' if row['same_identity'] else '  BELOW')
        extra = f'  [{"; ".join(row["notes"])}]' if row['notes'] else ''
        print(f'{Path(row["image"]).name}\t{score}{flag}{extra}')

    if grid_out:
        write_grid(rows, main_ref, grid_out)
    out = [{k: v for k, v in r.items() if k != '_crop'} for r in rows]
    if json_out:
        Path(json_out).write_text(json.dumps({'reference': refs, 'threshold': THRESHOLD, 'results': out},
                                             ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return 0


def write_grid(rows, main_ref, out):
    from PIL import Image, ImageDraw, ImageFont
    S, per = 220, 6
    try:
        font = ImageFont.truetype('arial.ttf', 15)
    except OSError:
        font = ImageFont.load_default()
    n = len(rows)
    W = per * (S + 8) + 8
    H = ((n + per - 1) // per) * (S + 44) + 8
    c = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(c)
    for i, row in enumerate(rows):
        x, y = 8 + (i % per) * (S + 8), 8 + (i // per) * (S + 44)
        d.text((x, y), Path(row['image']).stem[:30], fill='black', font=font)
        if row['_crop'] is None:
            d.text((x, y + S // 2), 'no face', fill='gray', font=font)
            continue
        crop = Image.fromarray(row['_crop'][:, :, ::-1])
        c.paste(crop.resize((S, S)), (x, y + 20))
        d.text((x, y + S + 22), f'{main_ref[:18]} {row["similarity"][main_ref]:.2f}', fill='black', font=font)
    c.save(out, quality=88)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):   # the Windows console is not UTF-8 by default
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('setup', help='download and verify the models')
    sub.add_parser('check', help='verify the models only')
    m = sub.add_parser('measure', help='score images against the reference face')
    m.add_argument('--ref', action='append', required=True, help='reference face (repeatable)')
    m.add_argument('--json', help='write the result as JSON')
    m.add_argument('--grid', help='write a grid with the face crops')
    m.add_argument('images', nargs='+')
    a = ap.parse_args()
    if a.cmd == 'setup':
        return setup()
    if a.cmd == 'check':
        return check()
    return measure(a.ref, a.images, a.json, a.grid)


if __name__ == '__main__':
    sys.exit(main())
