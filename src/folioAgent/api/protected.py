from fastapi import APIRouter,Depends
from folioAgent.api.deps import get_current_user

router = APIRouter(prefix="/api",dependencies=[Depends(get_current_user)])


@router.get('/api/documents')
def upload_doc():
    return {'ok'}