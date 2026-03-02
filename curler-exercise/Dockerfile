FROM ubuntu:22.04

RUN apt-get update && apt-get install -y curl

# Копируем скрипт
COPY script.sh /script.sh

# Делаем исполняемым
RUN chmod +x /script.sh

# Указываем интерпретатор явно
CMD ["/bin/bash", "/script.sh"]