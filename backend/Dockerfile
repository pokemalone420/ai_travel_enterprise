FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# copy full project into container so package imports work
COPY . .

EXPOSE 8000

CMD ["uvicorn", "ai_travel_enterprise.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
