# Image of the orders service
FROM python:3.13-slim

WORKDIR /app

# Install libraries first, so Docker can reuse this layer when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py catalog_client.py store.py db.py main.py ./

# Run as an ordinary user instead of root
RUN useradd --uid 10001 --no-create-home shop
USER 10001

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 5002
CMD ["python", "main.py"]
