# Free public deployment of the checker: one small image, standard library only.
#   docker build -t wa-policy-check .
#   docker run --rm -p 8000:8000 wa-policy-check
FROM python:3.12-slim
WORKDIR /app
COPY wapc ./wapc
COPY samples ./samples
RUN useradd --create-home --uid 10001 app
USER app
ENV HOST=0.0.0.0 PORT=8000 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health',timeout=3)"
CMD ["python", "-m", "wapc", "serve"]
