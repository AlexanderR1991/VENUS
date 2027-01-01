"""Publish the site tree of a checked survey merge, never a worktree or PR head."""
import argparse
import json
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen

REPO = 'AlexanderR1991/VENUS'
SITE = 'https://alexanderr1991.github.io/VENUS/'
REQUIRED = {'Atlas checks', 'Pyramid checks', 'Venus public page'}


def api(path, body=None, verb='POST'):
    args = ['gh', 'api', '--hostname', 'github.com', f'repos/{REPO}/{path}']
    if body is not None:
        args += ['-X', verb, '--input', '-']
    return json.loads(subprocess.check_output(args, input=json.dumps(body).encode()))


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def gate(sha, pulls, checks):
    require(any(p['merged_at'] and p['merge_commit_sha'] == sha and
                p['base']['ref'] == 'main' and p['base']['repo']['full_name'] == REPO
                for p in pulls), 'No merged main PR for this commit')
    latest = {}
    for run in sorted(checks, key=lambda x: (x['id'], x['run_attempt'])):
        if run['event'] == 'pull_request':
            latest[run['name']] = run
    require(REQUIRED.issubset(latest) and all(r['conclusion'] == 'success' for r in latest.values()),
            'Missing or unsuccessful pull request checks')


def update(sha, tree, previous, publish):
    require(api('commits/main')['sha'] == sha, 'Newer main exists')
    pages = api('commits/gh-pages')
    old = pages['commit']['tree']['sha']
    if tree == old:
        return 'already current'
    require(previous == old, 'Pages diverged from the parent site. Reconcile before publishing.')
    if not publish:
        return 'ready'
    commit = api('git/commits', dict(message='VENUS · survey '+sha, tree=tree, parents=[pages['sha']]))
    require(api('commits/main')['sha'] == sha, 'Newer main exists')
    # A concurrent Pages update prevents the fast-forward.
    api('git/refs/heads/gh-pages', dict(sha=commit['sha'], force=False), 'PATCH')
    return 'published'


def verify_live():
    gallery = json.loads(Path('site/media/radar/gallery.json').read_text(encoding='utf-8'))
    for delay in (0, 5, 10, 15, 20, 30, 45, 60):
        time.sleep(delay)
        try:
            for name in ('media/radar/gallery.json', gallery['rows'][0]['image'],
                         'expedition.css', 'expedition.js', 'maxwell.css', 'maxwell.js', 'VENUS-01.html',
                         'aufnahmen.html', 'images.html', 'verfahren.html', 'methods.html',
                         'radar-guide.css', 'radar-gallery.js', 'radar-reading.mjs', 'media/radar/reading.json', 'network-view.js', 'network-view.css', 'radar-network.mjs',
                         'second-look.js', 'media/radar/second-look.json', 'radar-gallery.css',
                         'radar-methods.js', 'radar-methods.css', 'media/radar/forecast.json', 'planet.js', 'planet.css',
                         'media/radar/priorities.json', 'planet-atlas.js',
                         'media/radar/context.json', 'media/radar/scan-progress.json',
                         'radar-lab.html', 'radar-lab.css', 'radar-lab.mjs', 'terrain-model.mjs', 'terrain-view.mjs', 'terrain-section.mjs', 'section-view.mjs', 'catalog-terrain.mjs',
                         'media/radar/echo-fields.json',
                         'media/radar/footprints.json', 'index.html', 'en.html', 'planet-research.js'):
                expected = (Path('site')/name).read_bytes()
                with urlopen(SITE+name, timeout=20) as res:
                    if res.read(len(expected)+1) != expected:
                        break
            else:
                print('Live atlas verified')
                return
        except OSError:
            continue
    raise RuntimeError('Live content differs from the checked tree')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--request-build', action='store_true',
                        help='Request a Pages build explicitly for Actions tokens')
    args = parser.parse_args()
    from tools.survey import refresh
    refresh()
    sha = git('rev-parse', 'HEAD')
    require(not git('status', '--porcelain'), 'Use a clean checkout')
    files = git('diff', '--name-only', 'HEAD^1', 'HEAD', '--', 'research/review/runs').splitlines()
    require(any(p.endswith('.json') for p in files), 'No review in this merge')
    pulls = api('commits/'+sha+'/pulls')
    pr = next(p for p in pulls if p['merge_commit_sha'] == sha and p['merged_at'])
    head = pr['head']['sha']
    checks = api('actions/runs?event=pull_request&head_sha='+head+'&per_page=100')['workflow_runs']
    gate(sha, [pr], [r for r in checks if r['head_sha'] == head])
    result = update(sha, git('rev-parse', 'HEAD:site'), git('rev-parse', 'HEAD^1:site'), args.publish)
    print(sha, result, flush=True)
    if args.publish:
        if args.request_build:
            api('pages/builds', {})
        verify_live()


if __name__ == '__main__':
    main()
