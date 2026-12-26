FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY support_desk support_desk
COPY company company
RUN useradd --create-home app && mkdir data && chown app data
USER app
ENV SD_HOST=0.0.0.0
EXPOSE 8010
CMD ["python", "-m", "support_desk"]
