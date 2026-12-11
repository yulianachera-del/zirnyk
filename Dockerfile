# Зірник на сервері: Python + Chromium (для PDF і картинок) + шрифти з кирилицею й астрологічними значками.
# Збірка:   docker build -t zirnyk .
# Запуск:   docker run -p 8501:8501 zirnyk      → http://localhost:8501
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NATAL_SERVER=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium fonts-dejavu-core fonts-noto-core fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Не збирати сайт із заглушками власника й пошти в політиці конфіденційності (legal.py)
RUN python -c "import legal; legal.check()"
RUN useradd --create-home zirnyk && chown -R zirnyk /app
USER zirnyk

EXPOSE 8501
# PORT задає хостинг (Render, Railway, Fly.io тощо); без нього — 8501.
CMD ["sh", "-c", "streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0 --server.headless=true --server.fileWatcherType=none --server.disconnectedSessionTTL=120 --browser.gatherUsageStats=false"]
