"""kraw.py SLUG : raw JSON of the Kaggle API's kernel calls for one notebook (to find its session id)."""
import sys,json
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest,ApiGetKernelSessionStatusRequest,ApiListKernelsRequest
api=KaggleApi(); api.authenticate(); slug=sys.argv[1]
def walk(o,path=''):
    if isinstance(o,dict):
        for k,v in o.items():
            if isinstance(v,(dict,list)): walk(v,path+'/'+k)
            elif 'ession' in k or k.lower().endswith('id') or 'status' in k.lower() or 'version' in k.lower(): print('  ',path+'/'+k,'=',str(v)[:60])
    elif isinstance(o,list):
        for i,v in enumerate(o[:3]): walk(v,path+'[%d]'%i)
with api.build_kaggle_client() as k:
    h=k.http_client() if callable(getattr(k,'http_client',None)) else getattr(k,'_http_client',None) or k.kernels.kernels_api_client._client
    for name,req in (('GetKernel',ApiGetKernelRequest()),('GetKernelSessionStatus',ApiGetKernelSessionStatusRequest())):
        req.user_name='moranzavdi'; req.kernel_slug=slug
        r=h._prepare_request('kernels.KernelsApiService',name,req); resp=h._session.send(r); print(name,resp.status_code); 
        try: walk(resp.json())
        except Exception as e: print('  not json',resp.text[:200])
