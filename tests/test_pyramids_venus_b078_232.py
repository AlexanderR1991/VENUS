"""Temporary acquisition on the VENUS measurement branch in a separate workspace."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv('GITHUB_REF') == 'refs/heads/research/venus-b078-232-messung' and
                         os.getenv('GITHUB_EVENT_NAME') == 'push', 'measurement branch only')
    def test_registered_batch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/'venus'
            shutil.copytree(Path(__file__).resolve().parents[1], folder,
                            ignore=shutil.ignore_patterns('.git', '.github', '__pycache__', '.venv'))
            task = folder/'batch.py'
            task.write_text(SCRIPT, encoding='utf-8')
            subprocess.run([sys.executable, str(task)], cwd=folder, check=True)


SCRIPT = r"""
import base64, json, os, runpy, subprocess, sys, zlib
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr
from tools.survey_worker import publish_local

job = 'B078-232'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job, sr.method())
visual = vr.path(job, vr.method())

def command(*args):
    return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

def emit(key, raw):
    data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0, len(data), 4800):
        print('VENUSDATA', key, i, data[i:i+4800], flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(), path.read_bytes())

def put(name, value):
    (grid.ROOT/name).write_text(value, encoding='utf8')

import shutil
shutil.copytree(grid.ROOT/'tests'/'batch232',grid.ROOT,dirs_exist_ok=True)
command('tools.survey','stage')
expected = {"visual:1a00391e":"ceb59e61215cfee6fd3beaf59bc0af7930c24af6a53cd566a471a7dab0f64bdd","visual:413e69e0":"14bff563c350d5feb8087a99c215516a54a9c8d2b0f12a042a40e01c0782ca06","visual:698d1e56":"2e8d7fa65a53db71d74eadf95bebff7231fc2cba564a097a31929451ab9423be","visual:cdf915e8":"9498e7267bf0ad65f3f7fcaa6213f93653530bf85c627c7dc57a30bcff288de3","visual:db7c0b6f":"77569dc5be7d3c5c2d81262d795bb239d632d04068525fc78dca33ea50f7c44e"}
geology = {"visual:db7c0b6f":{"geology":"mixed","place":"support","geo":{"de":"Ein heller Kern liegt in einem unvollständigen dunklen Saum. Eine kleine Geländekuppe mit unterschiedlich beleuchteten Flanken ist plausibel. Das helle Linienbündel darunter ist räumlich getrennt.","en":"A bright core sits within a partial dark rim. A low hill with differently illuminated slopes is plausible. The bright line cluster below is separate."},"test":{"de":"Die Kontur um den Kern in einem weiteren Blick verfolgen. Prüfen, ob der helle Fleck die Seite wechselt und die dunkle Begrenzung am selben Ort bleibt.","en":"Trace the outline around the core in a further look. Test whether the bright patch switches sides while the dark boundary stays in place."},"input":"77569dc5be7d3c5c2d81262d795bb239d632d04068525fc78dca33ea50f7c44e"},"visual:cdf915e8":{"geology":"mixed","place":"mixed","geo":{"de":"Am linken Ende der beiden flachen Linien biegt eine dritte Spur nach Südwesten ab. Zwei Rücken und eine einmündende Bruchlinie könnten die Form erzeugen. Das rechte Ende bleibt undeutlich. Der Versatz aus zwölf Umgebungsblöcken erklärt einen Teil des Bildunterschieds.","en":"A third trace turns southwest at the left end of the two nearly horizontal lines. Two ridges and a joining fracture could produce this shape. The right end remains indistinct. The offset from twelve surrounding blocks accounts for part of the image difference."},"test":{"de":"Die zwei Linien bis über den rechten Rand des Detailbilds verfolgen. An beiden Enden prüfen, ob der Abstand abnimmt oder die Linien getrennt weiterlaufen.","en":"Trace both lines beyond the right edge of the crop. Check whether their spacing decreases at both ends or the traces continue separately."},"input":"9498e7267bf0ad65f3f7fcaa6213f93653530bf85c627c7dc57a30bcff288de3"},"visual:413e69e0":{"geology":"mixed","place":"support","geo":{"de":"Der schmale helle Strich setzt sich nach unten schwach fort. Die Krümmung am oberen Ende spricht für eine Geländekante. Auch ein Streifen im Radarbild könnte den geraden Abschnitt betonen.","en":"The bright narrow trace fades into a faint continuation below. Curvature at the upper end suggests a terrain edge. A radar stripe could accentuate the straight segment."},"test":{"de":"Die Spaltenlage oberhalb und unterhalb des hellen Abschnitts vergleichen und in einer anders ausgerichteten Aufnahme nach demselben Bogen suchen.","en":"Compare column positions above and below the bright segment and look for the same curve in an acquisition with a different viewing geometry."},"input":"14bff563c350d5feb8087a99c215516a54a9c8d2b0f12a042a40e01c0782ca06"},"visual:1a00391e":{"geology":"against","place":"mixed","geo":{"de":"Der niedrige Bogen geht rechts in einen schrägen, hellen Zug über. Links nimmt der Kontrast deutlich ab. Ein abzweigender Rücken erklärt den Verlauf ohne geschlossenen Rand. Der Stereovergleich nach Lagevorhersage stützt eine wiederkehrende Kante.","en":"The shallow arc joins a bright oblique trace on the right. Contrast fades toward the left. A branching ridge accounts for the outline without a closed rim. The stereo comparison at the predicted position supports a recurring edge."},"test":{"de":"Den Schnittpunkt mit dem steilen Zug und die schwache Unterseite getrennt prüfen. Ein geschlossener Rand müsste auch unterhalb des Bogens eine zusammenhängende Kontur bilden.","en":"Test the junction with the steep trace separately from the faint lower side. A closed rim should also form a continuous contour below the arc."},"input":"ceb59e61215cfee6fd3beaf59bc0af7930c24af6a53cd566a471a7dab0f64bdd"},"visual:698d1e56":{"geology":"against","place":"mixed","geo":{"de":"Am unteren Rand des dunklen Feldes verzweigt sich der Saum in mehrere schmale Züge. Die Fortsetzung über den Knick hinaus passt zu einem Netz aus Brüchen und Rücken.","en":"The margin of the dark patch splits into several narrow traces below. Continuation past the bend is consistent with a network of fractures and ridges."},"test":{"de":"Den gesamten Rand im Übersichtsbild nachzeichnen und an der Abzweigung prüfen, ob die hellen Linien aus dem dunklen Feld herausführen oder eine gemeinsame Begrenzung bilden.","en":"Trace the full edge in the overview and test whether the bright lines leave the dark patch at the fork or form a single boundary."},"input":"2e8d7fa65a53db71d74eadf95bebff7231fc2cba564a097a31929451ab9423be"}}
lessons = [{"id":"028-transfer-232","window":"V078-237","channel":"directions","source":"research/review/runs/B078-232-3361b4008074b2fa.json","control":"research/survey/B078-232-transfer.json","note":"Das vorab festgelegte Paar aus V078-227 A2 erreicht in den 64 Linksfeldern von B078-232 höchstens 2/9 in V078-237 B2. Sechzig Felder erreichen 0/9, drei 1/9. In 14 auswertbaren Stereofeldern ergibt sich stets 0/9. Am besten Ort B2 versagen beide Ganzfeldfilter.","limit":"Ein Streifen mit durchgehend fehlendem Rechtsblick. Nur 14 von 64 Feldern sind in Stereo vollständig. Die neun Ausschnitte sind abhängig. Der Versuch begrenzt die räumliche Übertragbarkeit der zwei festen Verschiebungen.","nextTest":"Dasselbe Paar im nächsten Streifen mit vollständigem Rechtsblick unverändert prüfen. Die Zahl der gemeinsamen Felder vor der Auswertung festhalten."},{"id":"029-rounding-235","window":"V078-235","channel":"pyramid","source":"research/review/runs/B078-232-3361b4008074b2fa.json","control":"research/survey/B078-232-stereo.json","note":"Bei der Wiederholung des Formmaximums liefert 78,763° links 0,39920. Der eindeutig aus dem Linksblick rekonstruierte Winkel 78,76275634765625° liefert den gespeicherten Wert 0,39916. Im Stereomosaik bleibt der zentrale Wert 0,06897 gleich, sieben der 24 Nachbarwerte ändern sich.","limit":"Die Rundung beeinflusst die Abtastung an diesem Ort. Beide Varianten bleiben unter 0,65. Der Gegenblick darf niemals zur Wahl zwischen mehreren Ausgangslagen dienen.","nextTest":"Bei der nächsten Abweichung die ursprüngliche Lage ohne Zugriff auf das Gegenbild rekonstruieren. Bei mehrdeutiger Zuordnung oder verändertem Ausgangswert abbrechen und die Quelle separat prüfen."},{"id":"030-rotation-237","window":"V078-237","channel":"directions","source":"research/review/runs/B078-232-3361b4008074b2fa.json","control":"research/survey/B078-232-rotation.json","note":"A3 und A4 liefern beide 3,900 und 5,475 km in neun Ausschnitten, aber die kleineren Zwischenwinkel betragen 84° und 66°. Bei gemeinsamer Drehung in 60 Schritten erreicht A3 in A4 stets 0/9. Umgekehrt sind es bei 168° höchstens 2/9 trotz beider bestandener Ganzfeldfilter.","limit":"Nachträglich ausgewählte Nachbarn im selben Linksblick. Die Drehungen sind abhängig. Getestet werden feste Verschiebungen auf dem 3°-Raster. Die Messung entscheidet nicht über gemeinsame geologische Ursachen.","nextTest":"Bei der nächsten Gleichheit der Abstände vor der Drehung beide Zwischenwinkel vergleichen. Dieselben festen Paare auch in den übrigen Feldern prüfen, ohne ihre relative Öffnung zu verändern."},{"id":"031-offset-234","window":"V078-234","channel":"visual","source":"research/review/runs/B078-232-3361b4008074b2fa.json","control":"research/survey/B078-232-context.json","note":"Am Knick in V078-234 steigt die Korrelation mit StereoLook von −0,06653 auf +0,47675. Zwölf Umgebungsblöcke sagen einen Versatz von 43 Pixeln nach links und 12 nach unten voraus. Der stärkste Betrag unter acht versetzten Kontrollen ist 0,07665. Am Bogen in V078-238 gilt ein anderer Versatz von 32 nach links und 13 nach unten.","limit":"Nur zwei von fünf Markierungen erlauben den vollständigen Vergleich. Die Bilder waren schon sichtbar. Das Verfahren lässt die Zielfläche bei der Schätzung aus. Die Werte entscheiden weder über Bewegung noch Herkunft.","nextTest":"Für weitere Bögen die Vorhersage vor dem Öffnen des Stereobilds berechnen. Die Endpunkte einzeln testen und die lokale Vorhersage mit einer einheitlichen Verschiebung des ganzen Streifens vergleichen."}]
saved_digest='7ca2077602b49e9a27bfcabfd88821e3dcf7e16b29954bc522e6d5ab471d7f63'
expected_previews={"db7c0b6fd6b36abe.svg":"4076d7709ad390f2b8270d7cad86c04a8766ceb3da5892648ba87af8c1ac1757","a147e6f5fed4d11c.svg":"336fce261261140d272a162fcac9f7bd37a0382fdc3058be5785e69bd97d4922","cdf915e80079451a.svg":"b0e086a8c454ad5608a8eef0e9c7b0633b737b929fbdb6e3d58b8c4c71008614","413e69e0ecea832f.svg":"4a134e9f74be5ec0cc02d62d927f0719e9c7b6e68fc7f43dfcc73e8bb0f1ace9","a0c0a0b35e4cb412.svg":"ca2b579a73f0af258f9af6916f9420ddf7e06e29b97110ea549efd0e6eef5507","95afb25b8859739b.svg":"80bcf75b1e78a615afb56d9e25c52ce02f92ac057fc4c5293168d066f30c2f19","1a00391e62781235.svg":"5965504a4231a2c4aa0c3111ea549f76054133cdace9329135a51cac49cc0776","698d1e569097292d.svg":"b17071b6fe14ef166e8079a4af4734bb97e4542de06de3ebcd1eebbb3ac7b62e"}
from tools import atlas_priority, image_catalogue, planet_context, view_previews
current = json.loads(command('tools.atlas_priority','--pending'))
assert current == expected
assert not any(k in grid.read(grid.ROOT/'research/review/geology.json') for k in current)
p = grid.ROOT/'research/review/geology.json'
reviews = grid.read(p)
reviews.update(geology)
p.write_text(json.dumps(reviews,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
evidence(p)
for lesson in lessons:
    p=grid.ROOT/'research/review/lessons'/(lesson['id']+'.json')
    assert not p.exists()
    p.write_text(json.dumps(lesson,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    evidence(p)
assert json.loads(command('tools.atlas_priority','--pending'))=={}
print('PENDING 0',flush=True)
catalogue=grid.read(image_catalogue.OUTPUT)
old_index=grid.read(image_catalogue.INDEX)
previous=grid.read(atlas_priority.OUTPUT)
seen=set((grid.ROOT/'research/review/runs/priorities').glob('*.json'))
command('tools.survey','build')
command('tools.survey','check')
files,state=api.products()
files.update(sr.index(api.batches(files)))
paths=set(files) | {grid.ROOT/'site/media/radar'/p for p in ['footprints.json','context.json','scan-progress.json','priorities.json','gallery.json']}
paths.add(image_catalogue.INDEX)
paths.update(set((grid.ROOT/'research/review/runs/priorities').glob('*.json')) - seen)
after=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
new=grid.read(atlas_priority.OUTPUT)
assert index['oldestFirst']==old_index['oldestFirst']+[job]
assert after['rows'][8:]==catalogue['rows']
assert [r['side'] for r in after['rows'][:8]]==['Left']*8
assert all(v==new['records'][key] for key,v in previous['records'].items())
assert state['standardArea']['windows']==164
assert grid.read(visual)['digest']==saved_digest
for file in sorted(paths):
    evidence(file)
for path in list(grid.read(numeric)['records']):
    for side, v in path['views'].items():
        if v:
            a = view_previews.path(path['sha256'][side])
            assert grid.digest(a.read_bytes())==expected_previews[a.name]
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)

print(command('unittest','discover','-s','tests','-p','test_pyramids_stereo_precision.py','-v'),flush=True)

"""
