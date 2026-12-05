FROM python:3.13-slim

# ─── Python Dependencies ───
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ─── App Source ───
COPY app.py .
COPY _version.py .
COPY api/ ./api/
COPY core/ ./core/
COPY core_lib/ ./core_lib/
COPY scripts/ ./scripts/

# ─── Entrypoint Script ───
COPY prod_entrypoint.sh .
RUN chmod +x prod_entrypoint.sh

# ─── Expose Ports ───
EXPOSE 8000

# ─── Entry Point ───
ENTRYPOINT ["/app/prod_entrypoint.sh"]
CMD ["--host", "0.0.0.0", "--port", "8000"]