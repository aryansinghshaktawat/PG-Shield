FROM python:3.12-slim

RUN useradd --create-home --shell /bin/sh dashuser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY static ./static
RUN chown -R dashuser:dashuser /app

USER dashuser
EXPOSE 8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
