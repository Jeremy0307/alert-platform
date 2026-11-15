FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home appuser

COPY --chown=appuser:appuser main.py .
COPY --chown=appuser:appuser auth.py .
COPY --chown=appuser:appuser users.py .
COPY --chown=appuser:appuser messages.py .
COPY --chown=appuser:appuser message_targeting.py .
COPY --chown=appuser:appuser device_groups.py .
COPY --chown=appuser:appuser devices.py .
COPY --chown=appuser:appuser bootstrap_admin.py .
COPY --chown=appuser:appuser alembic.ini .
COPY --chown=appuser:appuser alembic/ ./alembic/

RUN chmod -R a+rX /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
