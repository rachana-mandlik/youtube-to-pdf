"""Serve on one private IPv4 address, with access limited to its subnet."""
import ipaddress
import sys
from flask import abort, request
from waitress import serve
from app import app

if __name__ == "__main__":
    interface = ipaddress.IPv4Interface(sys.argv[1])
    if not interface.ip.is_private or interface.ip.is_unspecified:
        raise SystemExit("Supply a private network address and prefix.")
    host = str(interface.ip)
    app.config["TRUSTED_HOSTS"] = [host]

    @app.before_request
    def local_only():
        if ipaddress.ip_address(request.remote_addr) not in interface.network:
            abort(403)

    print(f"http://{host}:5055/", flush=True)
    serve(app, host=host, port=5055, threads=2, max_request_body_size=100 * 1024 * 1024)
