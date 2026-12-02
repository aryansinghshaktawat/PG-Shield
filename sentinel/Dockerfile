FROM python:3.12-slim

RUN useradd --create-home --shell /bin/sh sentineluser
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY dam_sentinel.py .
RUN chown -R sentineluser:sentineluser /app

USER sentineluser
CMD ["python", "-u", "dam_sentinel.py"]
