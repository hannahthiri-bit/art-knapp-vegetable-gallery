#!/usr/bin/env python3
"""Downloads every tropical photo and care guide listed in tropical-images.tsv into a folder
called "Tropical Images" (files named "<Plant> Pic.jpg" and "<Plant> Guide.jpg").
Standard library only. Use --dry to check the names without downloading."""
import csv, os, re, sys, time, urllib.request, urllib.error
OUT = 'Tropical Images'
def clean(n):
    n = n.replace("'", '').replace('\u2019', '')
    n = re.sub(r'[^A-Za-z0-9 ._-]', ' ', n)
    return re.sub(r'\s+', ' ', n).strip()
def get(url, path, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if len(data) < 1000:
                raise ValueError('file too small (%d bytes)' % len(data))
            open(path, 'wb').write(data)
            return None
        except Exception as e:
            err = str(e)
            time.sleep(2 * (i + 1))
    return err
def main():
    dry = '--dry' in sys.argv
    rows = list(csv.reader(open('tropical-images.tsv', encoding='utf-8'), delimiter='\t'))[1:]
    jobs, seen = [], set()
    for r in rows:
        if not r or not r[0].strip():
            continue
        name = clean(r[0])
        base = name; k = 2
        while base.lower() in seen:
            base = '%s %d' % (name, k); k += 1
        seen.add(base.lower())
        if len(r) > 1 and r[1].strip(): jobs.append((r[1].strip(), base + ' Pic.jpg'))
        if len(r) > 2 and r[2].strip(): jobs.append((r[2].strip(), base + ' Guide.jpg'))
        else: print('No guide listed for:', name)
    print('%d plants, %d files' % (len(seen), len(jobs)))
    if dry:
        for u, f in jobs[:6]: print(' ', f, '<-', u)
        return
    os.makedirs(OUT, exist_ok=True)
    failed = []
    for i, (u, f) in enumerate(jobs, 1):
        e = get(u, os.path.join(OUT, f))
        if e: failed.append((f, e)); print('FAILED', f, e)
        elif i % 25 == 0: print('%d/%d' % (i, len(jobs)))
    print('Downloaded %d of %d files.' % (len(jobs) - len(failed), len(jobs)))
    if failed: sys.exit('Some files failed, see the list above.')
if __name__ == '__main__':
    main()
