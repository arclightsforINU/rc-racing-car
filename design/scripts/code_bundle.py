# Collects the stage 1 code the design page offers as zip downloads into design/code/:
# bundles.json holds every text file (path, unix mode, text), and binary files (sounds, fonts,
# images) are copied beside it, because the page fetches them separately and builds each zip itself.
# WheelMonitor's face models are gitignored and not bundled: its run scripts download them. The
# program's zip carries the car's code, its Arduino stand-ins and the simulator beside WheelMonitor, as
# in software/, because the demo build compiles the simulated car from them.
import datetime, json, os, shutil, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'design', 'code')
BINARY = {'.wav', '.ttf', '.png'}


def listed(repo):
    out = subprocess.run(['git', '-C', repo, 'ls-files', '--cached', '--others', '--exclude-standard'],
                         capture_output=True, text=True, check=True).stdout.split('\n')
    # Untracked files count, so macOS's folder metadata (.DS_Store, AppleDouble ._ files) is left out by name.
    return sorted({p for p in out if p and os.path.isfile(os.path.join(repo, p))
                   and '__pycache__' not in p and not os.path.basename(p).startswith(('.DS_Store', '._'))})


def walk(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder) for d, _, fs in os.walk(folder) for f in fs
                  if not f.startswith('.'))


def bundle(zipname, parts):
    """parts: (top folder in the zip, source folder, paths in it)."""
    files, media = [], []
    for name, folder, rel in ((name, folder, rel) for name, folder, paths in parts for rel in paths):
        src = os.path.join(folder, rel)
        entry = {'p': f'{name}/{rel}', 'm': os.stat(src).st_mode & 0o777}
        if os.path.splitext(rel)[1] in BINARY:
            served = f'code/{name}/{rel}'
            os.makedirs(os.path.dirname(os.path.join(ROOT, 'design', served)), exist_ok=True)
            shutil.copyfile(src, os.path.join(ROOT, 'design', served))
            media.append({**entry, 'u': served})
        else:
            files.append({**entry, 't': open(src, encoding='utf-8', newline='').read()})
    return {'zip': zipname, 'files': files, 'media': media}


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    software = os.path.join(ROOT, 'software')
    car = os.path.join(software, 'rc_car')
    pc = os.path.join(software, 'WheelMonitor')
    sim = [(name, os.path.join(software, name)) for name in ('rc_car', 'rc_car_tests', 'rc_car_sim')]
    today = datetime.date.today()
    data = {
        # MS-DOS date stamped on every zip entry
        'dosDate': (today.year - 1980) << 9 | today.month << 5 | today.day,
        'bundles': {
            'car': bundle('rc_car.zip', [('rc_car', car, walk(car))]),
            'pc': bundle('WheelMonitor.zip', [('WheelMonitor', pc, listed(pc))]
                         + [(name, folder, walk(folder)) for name, folder in sim]),
        },
    }
    json.dump(data, open(os.path.join(OUT, 'bundles.json'), 'w', encoding='utf-8'), ensure_ascii=False,
              separators=(',', ':'))
