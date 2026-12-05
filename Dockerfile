FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /data && chmod 777 /data
ENV CLOUD_MODE=1
ENV PORT=8080
ENV HK_DB_PATH=/data/HK_Traders_Data.db
VOLUME ["/data"]
EXPOSE 8080
CMD ["sh", "-c", "gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --threads 4 --timeout 120"]
