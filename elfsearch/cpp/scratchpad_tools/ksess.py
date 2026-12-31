"""ksess.py SLUG [cancel] : show a notebook's current session id and status; with 'cancel', stop that session (frees one of the account's five batch CPU sessions)."""
import sys
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest,ApiGetKernelSessionStatusRequest,ApiCancelKernelSessionRequest
api=KaggleApi(); api.authenticate(); slug=sys.argv[1]
with api.build_kaggle_client() as k:
    c=k.kernels.kernels_api_client
    r=ApiGetKernelRequest(); r.user_name='moranzavdi'; r.kernel_slug=slug; g=c.get_kernel(r); m=g.metadata
    sid=getattr(m,'kernel_session_id',None) or getattr(m,'current_kernel_session_id',None)
    print(slug,'| private',getattr(m,'is_private',None),'| version',getattr(m,'current_version_number',None),'| session',sid,'| fields',[a for a in dir(m) if 'session' in a.lower() and not a.startswith('_')])
    s=ApiGetKernelSessionStatusRequest(); s.user_name='moranzavdi'; s.kernel_slug=slug; print('status',c.get_kernel_session_status(s).status)
    if len(sys.argv)>2 and sys.argv[2]=='cancel' and sid:
        q=ApiCancelKernelSessionRequest(); q.kernel_session_id=sid; x=c.cancel_kernel_session(q); print('cancel sent:',getattr(x,'error_message',None) or 'ok'); print('status',c.get_kernel_session_status(s).status)
