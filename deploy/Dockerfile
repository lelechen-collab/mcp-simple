FROM 10.67.75.23/algorithm/python:3.12-slim

USER root

ENV http_proxy=http://10.67.74.65:8888
ENV https_proxy=http://10.67.74.65:8888
ENV ftp_proxy=http://10.67.74.65:8888
ENV NO_PROXY=localhost,127.0.0.1,192.168.0.0/16
ENV PATH=$HOME/.local/bin:$PATH
ENV UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

ENV PYARROW_IGNORE_TIMEZONE=1

RUN if [ -f /etc/apt/sources.list ]; then sed -i 's/archive.ubuntu.com/mirrors.aliyun.com/g' /etc/apt/sources.list; fi

 RUN if command -v apt-get &> /dev/null; then \
     apt-get update && \
     apt-get upgrade -y && \
     apt-get dist-upgrade -y && \
     apt-get install -y wget curl git passwd sudo autossh && \
     apt-get clean && \
     rm -rf /var/lib/apt/lists/*; \
     fi

RUN curl -LsSf https://astral.sh/uv/install.sh | sh && \
    ls -la /root/.local/bin && \
    echo "UV installed at: $(which uv)"

RUN mkdir -p /root/.ssh
COPY ssh/id_rsa /root/.ssh/
COPY ssh/id_rsa.pub /root/.ssh/
COPY ssh/id_ed25519 /root/.ssh/
COPY ssh/id_ed25519.pub /root/.ssh/
RUN chmod 700 /root/.ssh
RUN chmod 600 /root/.ssh/id_rsa /root/.ssh/id_ed25519
RUN chmod 644 /root/.ssh/id_rsa.pub /root/.ssh/id_ed25519.pub

RUN echo "Host 10.67.74.84" >> /root/.ssh/config && \
    echo "    StrictHostKeyChecking no" >> /root/.ssh/config && \
    echo "    UserKnownHostsFile /dev/null" >> /root/.ssh/config && \
    echo "    IdentityFile ~/.ssh/id_rsa" >> /root/.ssh/config && \
    echo "    IdentityFile ~/.ssh/id_ed25519" >> /root/.ssh/config && \
    chmod 600 /root/.ssh/config

WORKDIR /app
RUN git clone --recurse-submodules git@10.67.74.84:sgc/sgc_algorithm.git
RUN git clone --recurse-submodules git@10.67.74.84:sgc/intelligent_vibration.git
# RUN git clone http://10.67.74.84:8929/sgc/sgc_algorithm.git

WORKDIR /app/sgc_algorithm

RUN ls -la /root/.local/bin && \
    /root/.local/bin/uv venv && \
    /root/.local/bin/uv sync

WORKDIR /app/intelligent_vibration

RUN ls -la /root/.local/bin && \
    /root/.local/bin/uv venv && \
    /root/.local/bin/uv sync

EXPOSE 22 5000 5001 8030 8031 8032 8060 8061

CMD ["/home/start.sh"]