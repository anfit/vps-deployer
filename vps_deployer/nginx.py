from __future__ import annotations

from .models import Deployment


def nginx_name(deployment: Deployment) -> str:
    if not deployment.http_proxy:
        raise ValueError("deployment has no HTTP proxy")
    return deployment.http_proxy.name


def render_proxy(deployment: Deployment) -> str:
    proxy = deployment.http_proxy
    if not proxy:
        raise ValueError("deployment has no HTTP proxy")
    headers = """        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;"""
    if proxy.websocket:
        headers += """
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";"""
    security_headers = f"""        proxy_hide_header X-Content-Type-Options;
        proxy_hide_header Referrer-Policy;
        add_header X-Content-Type-Options "nosniff" always;
        add_header Referrer-Policy "{proxy.referrer_policy}" always;"""
    if proxy.tls:
        security_headers += """
        proxy_hide_header Strict-Transport-Security;
        add_header Strict-Transport-Security "max-age=31536000" always;"""
    if proxy.tls and proxy.acme_webroot:
        http = f"""server {{
    listen 80;
    server_name {proxy.domain};
    server_tokens off;
    location ^~ /.well-known/acme-challenge/ {{
        root {proxy.acme_webroot};
        default_type text/plain;
        try_files $uri =404;
    }}
    location / {{
        return 308 https://{proxy.domain}$request_uri;
    }}
}}

"""
    elif proxy.tls:
        http = f"""server {{
    listen 80;
    server_name {proxy.domain};
    server_tokens off;
    return 308 https://{proxy.domain}$request_uri;
}}

"""
    else:
        http = f"""server {{
    listen 80;
    server_name {proxy.domain};
    server_tokens off;
    location / {{
        proxy_pass {proxy.upstream};
{headers}
{security_headers}
    }}
}}

"""
    if not proxy.tls:
        return http
    return http + f"""server {{
    listen 443 ssl;
    server_name {proxy.domain};
    server_tokens off;
    ssl_certificate {proxy.certificate};
    ssl_certificate_key {proxy.certificate_key};
    location / {{
        proxy_pass {proxy.upstream};
{headers}
{security_headers}
    }}
}}
"""
