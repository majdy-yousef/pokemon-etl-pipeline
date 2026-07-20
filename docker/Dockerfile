# Building Stage
FROM ubuntu:25.10 AS builder

# Update package index and install necessary packages for building Python extensions
RUN apt update && \
    apt upgrade -y && \
    apt install -y --no-install-recommends \
        python3-dev \
        python3-venv && \
    apt autoremove -y && \
    apt clean && \
    rm -rf /var/lib/apt/lists/*

# Set the working directory inside the container
WORKDIR /pipeline

# Create Python virtual environment
RUN python3 -m venv /venv
ENV PATH="/venv/bin:$PATH"

# Install Poetry inside the virtual environment
RUN pip install --upgrade pip && \
    pip install --no-cache-dir poetry

# Copy dependency metadata first to improve Docker layer caching
COPY pyproject.toml poetry.lock ./

# Install runtime dependencies from Poetry without creating a nested virtual environment
RUN poetry config virtualenvs.create false && \
    poetry install --only main --no-root --no-interaction --no-ansi

# Copy the pipeline files into the working directory
COPY . .

# Install the project as a Python package
RUN poetry install --only main --no-interaction --no-ansi

# Production Stage
FROM ubuntu:25.10

# Maintainer label for identifying the author of the image
LABEL org.opencontainers.image.authors="Majdy Yousef"

# Install Python in the production stage
RUN apt update && \
    apt upgrade -y && \
    apt install -y --no-install-recommends \
        python3 && \
    apt clean && \
    rm -rf /var/lib/apt/lists/*

# Create a new user and group to run the application securely without root privileges
RUN groupadd mygroup && \
    useradd -g mygroup myuser

# Set the working directory inside the container
WORKDIR /pipeline

# Copy the virtual environment and application files from the building stage to the production stage
COPY --from=builder /venv /venv
COPY --from=builder /pipeline /pipeline

# Activate the virtual environment
ENV PATH="/venv/bin:$PATH"

# Change ownership of the /pipeline directory to the new user then give the user read and write permissions
RUN chown -R myuser:mygroup /pipeline && \
    chmod -R u+rw /pipeline

# Switch to user
USER myuser

# Run the Pipeline
CMD ["python3","etl/pipeline.py"]