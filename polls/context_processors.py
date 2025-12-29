import time
import jwt
from django.conf import settings

def centrifugo_context(request):
    context = {}
    if request.user.is_authenticated:
        token = jwt.encode({
            "sub": str(request.user.id),
            "exp": int(time.time()) + 3600
        }, settings.CENTRIFUGO_HMAC_SECRET, algorithm="HS256")

        context.update({
            'centrifugo_token': token,
            'centrifugo_url': settings.CENTRIFUGO_URL,
        })
    return context