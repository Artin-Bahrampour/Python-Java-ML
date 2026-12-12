FROM python:3.12-slim
WORKDIR /service
COPY python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY python .
RUN python -m app.train
EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
