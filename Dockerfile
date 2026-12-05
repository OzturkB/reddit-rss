FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user for security
RUN groupadd --system nonroot && useradd --system --gid nonroot nonroot && \
    chown -R nonroot:nonroot /app && \
    chmod u+x /app/docker-healthcheck
USER nonroot

# Expose port
EXPOSE 8000

HEALTHCHECK --interval=30m --timeout=10s --start-period=10s \
  CMD ["/app/docker-healthcheck || exit 1"]

# Run the server
CMD ["python", "server.py"]