FROM python:3.12.8-slim
WORKDIR /app
COPY . .
CMD ["python", "run.py", "data/sample.json"]
