# Image Airflow officielle étendue (méthode recommandée par la documentation Airflow,
# plutôt que _PIP_ADDITIONAL_REQUIREMENTS) : pilote neo4j, décompression zstd, export xlsx/PNG.
FROM apache/airflow:3.4.1-python3.12
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir "apache-airflow==3.4.1" -r /requirements.txt
