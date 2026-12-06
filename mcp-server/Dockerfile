FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .
COPY sample_nachaetbang.txt .
COPY dev_a_parser/ ./dev_a_parser/
COPY dev_b_judge/ ./dev_b_judge/
COPY dev_c_infra/ ./dev_c_infra/

EXPOSE 8000

CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}"]
