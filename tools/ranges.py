import requests
import io, threading, tifffile
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
local=threading.local()
def subset(url,a,n,etag=None):
    if not hasattr(local,'session'):
        local.session=requests.Session()
        local.session.mount('https://', HTTPAdapter(max_retries=Retry(
            total=4,backoff_factor=.6,status_forcelist=(429,500,502,503,504))))
    headers={'Range':f'bytes={a}-{a+n-1}'}
    if etag: headers['If-Match']=etag
    with local.session.get(url, headers=headers,stream=True,timeout=(15,35)) as res:
        assert res.status_code==206 and res.headers['Content-Range'].startswith(f'bytes {a}-{a+n-1}/')
        data=res.content
        assert len(data)==n
        return data,res.headers['ETag']

