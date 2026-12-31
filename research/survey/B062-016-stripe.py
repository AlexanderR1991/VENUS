"""Post-selection check of a dark dotted column using raw FMAP digital numbers."""
import json
import numpy as np

from tools import survey_review, visual_sheets
from tools.survey_grid import identity, read

JOB = 'B062-016'
WINDOW = 'V062-021'


def profile(a, x):
    # Absolute difference between successive rows within each column.
    # Eight separate strips to avoid attributing one local edge to the entire image.
    out = []
    for z in np.split(a[:, x-12:x+13], 8, axis=0):
        dz = np.abs(np.diff(z.astype('f8'), axis=0))
        out.append(dict(meanJump=round(float(dz.mean()), 3),
                        maxColumn=x-12+int(dz.mean(axis=0).argmax()),
                        extreme=int((dz >= 80).sum()), pairs=int(dz.size)))
    return dict(centre=x, stripes=out, extreme=sum(t['extreme'] for t in out),
                pairs=sum(t['pairs'] for t in out))


def report():
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    assert batch['payload_sha256'] == identity(batch['records'])
    record = next(r for r in batch['records'] if r['id'] == WINDOW)
    z = visual_sheets.grid(record,'Left')
    assert z.shape == (768,1536) and np.isfinite(z).all()
    # Normalized x from the frozen first reading. No shift to the peak.
    x = round(.520*(z.shape[1]-1))
    refs = [profile(z,x+k) for k in (-192,-96,0,96,192)]
    return dict(job=JOB,window=WINDOW,look='Left',source=record['sha256']['Left'],
                addedAreaKm2=0,postHoc=True,firstX=x,columns=25,stripHeight=96,
                thresholdDN=80,profiles=refs)


if __name__ == '__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
