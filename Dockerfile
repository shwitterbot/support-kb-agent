FROM python:3.12-slim
WORKDIR /service
COPY pyproject.toml .
COPY app app
RUN pip install --no-cache-dir . && useradd --create-home support
USER support
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
