FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y g++ python3 python3-pip mysql-client default-jdk && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY judge_engine/ judge_engine/
RUN cd judge_engine && make && make install
COPY . .
EXPOSE 5000
CMD ["python3", "app.py"]
