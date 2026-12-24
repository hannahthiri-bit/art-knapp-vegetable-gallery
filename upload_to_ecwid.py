#!/usr/bin/env python3
"""
Uploads the vegetable photos + signs to an Ecwid store as HIDDEN products and saves the image web addresses.
Uses only Python's standard library (no installs).

SETUP (do not paste your token anywhere except your own terminal):
  Windows (cmd):   set ECWID_STORE_ID=115212040
                   set ECWID_SECRET_TOKEN=secret_xxxxxxxx
  Mac/Linux:       export ECWID_STORE_ID=115212040
                   export ECWID_SECRET_TOKEN=secret_xxxxxxxx

RUN:
  python upload_to_ecwid.py "C:\\path\\to\\Art Knapp Vegetable Images" --dry     (checks file matching only)
  python upload_to_ecwid.py "C:\\path\\to\\Art Knapp Vegetable Images" --limit 3   (TEST: first 3 plants)
  python upload_to_ecwid.py "C:\\path\\to\\Art Knapp Vegetable Images"             (all plants)

Output: ecwid-image-urls.csv  (plant, photo address, sign address, product id)
Each plant becomes ONE disabled product (hidden from the shop) with the photo as the main image and the sign as a gallery image.
"""
import os, sys, re, json, csv, time, urllib.request, urllib.error

def norm(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\(1\)', '', s.lower()))
def strip_kind(s):
    return re.sub(r'(tomato|pepper|cucumber)$', '', s)

def match_files(folder):
    files = os.listdir(folder)
    photos, signs = {}, {}
    for f in sorted(files):
        low = f.lower()
        if low.endswith(('.jfif', '.jpg', '.jpeg', '.png')) and not re.search(r'sign(\(1\))?\.\w+$', low):
            base = re.sub(r'\.\w+$', '', f)
            key = strip_kind(re.sub(r'pic$', '', norm(base)).replace('tomatotomato', 'tomato'))
            if '(1)' in f and key in photos:
                continue
            photos[key] = f
        elif re.search(r'\s*sign(\(1\))?\.\w+$', f, re.I):
            base = re.sub(r'\s*sign(\(1\))?\.\w+$', '', f, flags=re.I)
            key = strip_kind(norm(base)).replace('tamaccio', 'tomaccio')
            if '(1)' in f and key in signs:
                continue
            signs[key] = f
    plants = []
    for key in sorted(set(photos) | set(signs)):
        photo = photos.get(key)
        sign = signs.get(key)
        name = re.sub(r'\.\w+$', '', photo or sign)
        name = re.sub(r'(?i)\s*sign(\(1\))?$', '', name)
        name = re.sub(r'(?i)\s*pic$', '', name).replace('(1)', '').strip()
        plants.append({'name': name, 'photo': photo, 'sign': sign})
    return plants

STORE = os.environ.get('ECWID_STORE_ID')
TOKEN = os.environ.get('ECWID_SECRET_TOKEN')
API = 'https://app.ecwid.com/api/v3/%s' % STORE

def call(method, path, body=None, content_type='application/json', retries=4):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    for attempt in range(retries):
        req = urllib.request.Request(API + path, data=data, method=method)
        req.add_header('Authorization', 'Bearer ' + TOKEN)
        if data is not None:
            req.add_header('Content-Type', content_type)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode() or '{}')
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(5 * (attempt + 1)); continue
            raise SystemExit('Ecwid error %s on %s %s: %s' % (e.code, method, path, e.read().decode()[:400]))

def mime(f):
    return 'image/png' if f.lower().endswith('.png') else 'image/jpeg'

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        raise SystemExit(__doc__)
    folder = args[0]
    plants = match_files(folder)
    dry = '--dry' in sys.argv
    limit = None
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])
    if limit:
        plants = plants[:limit]
    print('Matched %d plants.' % len(plants))
    for p in plants:
        if not p['photo'] or not p['sign']:
            print('  MISSING:', p)
    if dry:
        for p in plants[:10]:
            print(' ', p)
        return
    if not STORE or not TOKEN:
        raise SystemExit('Set ECWID_STORE_ID and ECWID_SECRET_TOKEN first (see the top of this file).')
    rows = []
    for i, p in enumerate(plants, 1):
        prod = call('POST', '/products', {'name': 'ZZ VEG PAGE IMAGES - ' + p['name'], 'price': 0, 'enabled': False})
        pid = prod['id']
        if p['photo']:
            with open(os.path.join(folder, p['photo']), 'rb') as fh:
                call('POST', '/products/%s/image' % pid, fh.read(), mime(p['photo']))
        if p['sign']:
            with open(os.path.join(folder, p['sign']), 'rb') as fh:
                call('POST', '/products/%s/gallery' % pid, fh.read(), mime(p['sign']))
        info = call('GET', '/products/%s' % pid)
        photo_url = info.get('originalImageUrl') or info.get('imageUrl') or ''
        gal = info.get('galleryImages') or []
        sign_url = (gal[0].get('originalImageUrl') or gal[0].get('url')) if gal else ''
        rows.append([p['name'], photo_url, sign_url, pid])
        print('%d/%d %s' % (i, len(plants), p['name']))
        time.sleep(0.3)
    with open('ecwid-image-urls.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['plant', 'photo_url', 'sign_url', 'product_id'])
        w.writerows(rows)
    print('Done. Saved ecwid-image-urls.csv')

if __name__ == '__main__':
    main()
