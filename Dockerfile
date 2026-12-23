FROM python:3.12-slim-bookworm
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright PYTHONUNBUFFERED=1
WORKDIR /app
# Playwright's Node driver needs libatomic even to install Chromium.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && playwright install --with-deps chromium --only-shell && chmod -R a+rX /ms-playwright
COPY tools/app.py tools/app.py
COPY docs/index.html docs/index.html
USER 10001
ENV HOME=/tmp
CMD ["sh","-c","exec waitress-serve --listen=0.0.0.0:${PORT:-10000} --threads=2 --max-request-body-size=2097152 tools.app:app"]
