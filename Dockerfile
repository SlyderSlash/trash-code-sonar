FROM python:3.11-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
# smell/vuln volontaires : root, pas de HEALTHCHECK
CMD ["python", "-m", "app.main"]
