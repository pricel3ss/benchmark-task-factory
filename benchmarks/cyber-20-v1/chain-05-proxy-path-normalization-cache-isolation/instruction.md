From: Staff Infrastructure & Edge Security Engineer
Subject: Edge Proxy & Backend Trust-Boundary Hardening

Our customer portal is served via Nginx (`/etc/nginx/conf.d/app.conf`, listening on `127.0.0.1:8080`) in front of the application backend under `/workspace/service` (`127.0.0.1:8000`, managed via `/workspace/stack.sh start|restart|status`).

Audit both the Nginx proxy configuration and the backend service, and remediate every critical and high-severity vulnerability in path-based access control, proxy header trust, and HTTP response caching without breaking normal public pages or authenticated user/admin endpoints.
