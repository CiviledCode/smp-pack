#!/usr/bin/env python3
"""Run the pre-fix and patched formatter inside disposable production Fabric JVMs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-template', type=Path, required=True,
                        help='Disposable materialized Java17/MC1.20.1/Loader0.19.5 server; never production')
    parser.add_argument('--java-home', type=Path, required=True)
    args = parser.parse_args()
    template = args.server_template.resolve()
    if template == Path('/srv/minecraft') or 'scratch' not in template.parts:
        raise ValueError('Template must be an explicitly disposable scratch instance')
    work = Path(tempfile.mkdtemp(prefix='wthit-cache-regression.', dir=os.environ['TMPDIR']))
    print(f'Evidence: {work}', flush=True)
    libraries = sorted((template / 'libraries').rglob('*.jar'))
    classes = work / 'classes'
    classes.mkdir()
    subprocess.run([str(args.java_home / 'bin/javac'), '--release', '17', '-cp', os.pathsep.join(map(str, libraries)),
                    '-d', str(classes), str(HERE / 'acceptance/CacheRegression.java')], check=True)
    harness = work / 'regression.jar'
    with zipfile.ZipFile(harness, 'w') as archive:
        for path in classes.rglob('*.class'):
            archive.write(path, path.relative_to(classes))
        archive.writestr('fabric.mod.json', json.dumps({
            'schemaVersion': 1, 'id': 'grxm_wthit_regression', 'version': '1.0.0',
            'name': 'Disposable WTHIT cache regression', 'environment': '*',
            'entrypoints': {'main': ['dev.grxm.wthit.acceptance.CacheRegression']},
            'depends': {'fabricloader': '>=0.19.5', 'wthit': '*', 'inline': '*'}}))
    original = next((template / 'mods').glob('wthit-1.20.1-fabric-8.21.1.jar'))
    patched = ROOT / 'mods/wthit-1.20.1-fabric-8.21.1+grxm.1.jar'
    results = []
    for label, artifact in [('original', original), ('patched', patched)]:
        instance = work / label
        instance.mkdir()
        for directory in ('libraries', 'versions'):
            (instance / directory).symlink_to(template / directory, target_is_directory=True)
        shutil.copy2(template / 'fabric-server.jar', instance / 'fabric-server.jar')
        (instance / 'mods').mkdir()
        for jar in (template / 'mods').glob('*.jar'):
            if jar.name.startswith('wthit-'):
                continue
            shutil.copy2(jar, instance / 'mods' / jar.name)
        shutil.copy2(artifact, instance / 'mods' / artifact.name)
        shutil.copy2(harness, instance / 'mods' / harness.name)
        # The initializer exits before server creation: no port or world is opened.
        with (instance / 'regression.log').open('w') as log:
            outcome = subprocess.run([str(args.java_home / 'bin/java'), '-Xmx2G',
                f'-Dwthit.fixture={HERE / "acceptance/legacy-cache.json"}', '-jar', 'fabric-server.jar', 'nogui'],
                cwd=instance, stdout=log, stderr=subprocess.STDOUT, timeout=180)
        text = (instance / 'regression.log').read_text()
        if 'Loading Minecraft 1.20.1 with Fabric Loader 0.19.5' not in text:
            raise AssertionError(f'Wrong/unverified runtime: {instance}/regression.log')
        if label == 'original':
            if not (outcome.returncode != 0 and 'WTHIT_REGRESSION_FAIL' in text
                    and 'keepData' in text and 'this.components' in text):
                raise AssertionError(f'Original did not reproduce expected defect: {instance}/regression.log')
        elif outcome.returncode != 0 or 'WTHIT_REGRESSION_PASS' not in text:
            raise AssertionError(f'Patched regression failed: {instance}/regression.log')
        result = {'artifact': label, 'sha256': hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  'exit': outcome.returncode, 'log': str(instance / 'regression.log')}
        results.append(result)
        print(json.dumps(result), flush=True)
    (work / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print('PASS: original exception reproduced; patched legacy-cache and save/reload regression passed')


if __name__ == '__main__':
    main()
