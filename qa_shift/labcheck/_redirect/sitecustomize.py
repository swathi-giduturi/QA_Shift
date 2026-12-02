"""Loaded by the Python processes a lab check starts (through PYTHONPATH).

The labs hard-code http://127.0.0.1:8000. When QA_SHIFT_LABCHECK_TARGET is set, every httpx and
requests call to port 8000 on this machine is sent to the temporary check server instead, so a
learner's code can never reach the shared app on :8000.
"""
import os

_target = os.environ.get("QA_SHIFT_LABCHECK_TARGET", "")
if _target:
    _host, _, _port = _target.partition(":")
    _LOCAL = {"127.0.0.1", "localhost", "::1", "[::1]"}

    try:
        import httpx

        def _fix(request):
            url = request.url
            if url.host in _LOCAL and (url.port or 80) == 8000:
                request.url = url.copy_with(host=_host, port=int(_port))
                request.headers["Host"] = _target

        _send = httpx.Client.send

        def _client_send(self, request, *args, **kwargs):
            _fix(request)
            return _send(self, request, *args, **kwargs)

        httpx.Client.send = _client_send

        _asend = httpx.AsyncClient.send

        async def _async_send(self, request, *args, **kwargs):
            _fix(request)
            return await _asend(self, request, *args, **kwargs)

        httpx.AsyncClient.send = _async_send
    except Exception:  # httpx not installed in this environment
        pass

    try:
        import requests

        _rsend = requests.Session.send

        def _session_send(self, request, *args, **kwargs):
            for local in ("127.0.0.1:8000", "localhost:8000", "[::1]:8000"):
                marker = "//" + local
                if marker in request.url:
                    request.url = request.url.replace(marker, "//" + _target, 1)
                    break
            return _rsend(self, request, *args, **kwargs)

        requests.Session.send = _session_send
    except Exception:  # requests not installed in this environment
        pass
