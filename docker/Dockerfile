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

# Copy the requirements file into the container
COPY ../requirements.txt .

# Upgrade pip and install Python dependencies specified in requirements.txt
RUN pip install --upgrade pip && \
    pip install --upgrade --no-cache-dir --no-compile -r requirements.txt

# Copy the pipline files into the working directory
COPY ../ .

# Install the project as a Python package
RUN pip install .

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

# Copy the virtural environment and application files from the builing stage to the production stage
COPY --from=builder /venv /venv
COPY --from=builder /pipeline /pipeline

# Activate the virtual environment
ENV PATH="/venv/bin:$PATH"

# Change ownership of the /app directory to the new user then give the user read and write permissions for all files in /app
RUN chown -R myuser:mygroup /pipeline && \
    chmod -R u+rw /pipeline

# Switch to user
USER myuser

# Run the Pipline
CMD ["python3","etl/pipeline.py"]