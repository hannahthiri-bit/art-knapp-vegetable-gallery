#!/usr/bin/env python3
"""Adds the nursery photo (main image) and sign (gallery image) to products that ALREADY exist in the Ecwid store.
Needs, in the same folder: nursery-manifest.json (plant, photo file, sign file), ecwid-product-ids-nursery.json
(plant name -> Ecwid product id) and the image files themselves. Standard library only.
Run:  python update_nursery_images.py . --dry | --limit 3 | (nothing = all)
Output: ecwid-nursery-image-urls.csv (plant, photo_url, sign_url, product_id)"""
import os, sys, json, csv, time, urllib.request, urllib.error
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
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        raise SystemExit(__doc__)
    folder = args[0]
    manifest = json.load(open(os.path.join(folder, 'nursery-manifest.json'), encoding='utf-8'))
    ids = json.load(open(os.path.join(folder, 'ecwid-product-ids-nursery.json'), encoding='utf-8'))
    work, problems = [], []
    for p in manifest:
        pid = ids.get(p['name'])
        if not pid: problems.append('NO PRODUCT ID FOR: ' + p['name']); continue
        for k in ('pic', 'sign'):
            if not os.path.exists(os.path.join(folder, p[k])): problems.append('MISSING FILE: ' + p[k])
        work.append((p, pid))
    for x in problems: print(' ', x)
    if '--limit' in sys.argv:
        work = work[:int(sys.argv[sys.argv.index('--limit') + 1])]
    print('Matched %d plants to existing products.' % len(work))
    if '--dry' in sys.argv:
        for p, pid in work[:10]: print('  %s -> product %s | %s | %s' % (p['name'], pid, p['pic'], p['sign']))
        return
    if problems: raise SystemExit('Fix the problems above first.')
    if not STORE or not TOKEN: raise SystemExit('Set ECWID_STORE_ID and ECWID_SECRET_TOKEN first.')
    rows = []
    for k, (p, pid) in enumerate(work, 1):
        before = call('GET', '/products/%s' % pid)
        with open(os.path.join(folder, p['pic']), 'rb') as fh:
            call('POST', '/products/%s/image' % pid, fh.read(), 'image/jpeg')
        if not (before.get('galleryImages') or []):
            with open(os.path.join(folder, p['sign']), 'rb') as fh:
                call('POST', '/products/%s/gallery' % pid, fh.read(), 'image/jpeg')
        info = call('GET', '/products/%s' % pid)
        gal = info.get('galleryImages') or []
        rows.append([p['name'], info.get('originalImageUrl') or info.get('imageUrl') or '',
                     (gal[0].get('originalImageUrl') or gal[0].get('url')) if gal else '', pid])
        print('%d/%d %s' % (k, len(work), p['name']))
        time.sleep(0.3)
    with open('ecwid-nursery-image-urls.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['plant', 'photo_url', 'sign_url', 'product_id']); w.writerows(rows)
    print('Done. Saved ecwid-nursery-image-urls.csv')
if __name__ == '__main__':
    main()
