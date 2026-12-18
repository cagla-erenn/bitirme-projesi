from pathlib import Path
from django.conf import settings
from django.http import FileResponse, HttpResponse


def index(request):
    """Serve the compiled independent SPA for the single-command local demo."""
    path = Path(settings.BASE_DIR).parent / 'frontend' / 'dist' / 'index.html'
    if not path.is_file():
        return HttpResponse('Frontend build missing. Run npm ci and npm run build in frontend/.', status=503, content_type='text/plain')
    response = FileResponse(path.open('rb'), content_type='text/html; charset=utf-8')
    response['Cache-Control'] = 'no-store'
    return response
