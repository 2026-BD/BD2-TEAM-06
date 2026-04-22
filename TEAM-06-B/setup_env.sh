#!/bin/bash

echo " Inizio setup ambiente MyBody..."

# 1. Controllo e installazione Docker
if ! [ -x "$(command -v docker)" ]; then
  echo " Docker non è installato."
  
  if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo " Sistema Linux rilevato. Provo l'installazione automatica..."
    sudo apt update && sudo apt install docker.io docker-compose -y
    sudo systemctl start docker
    sudo usermod -aG docker $USER
    echo " Docker installato. Nota: potresti dover riavviare la sessione per i permessi."
  else
    echo " Sistema Windows/Mac rilevato."
    echo " Non posso installare Docker Desktop automaticamente."
    echo " Scaricalo da qui: https://www.docker.com/products/docker-desktop/"
    exit 1
  fi
else
  echo " Docker è già installato."
fi

# 2. Avvio Database
echo " Avvio MongoDB..."
docker compose up -d

# 3. Setup Python
echo " Configurazione Python..."
python3 -m venv venv
source venv/bin/activate

echo " Installazione dipendenze..."
if [ -f requirements.txt ]; then
    pip install -r requirements.txt
else
    pip install pymongo
fi

echo " Setup completato! Digita 'source venv/bin/activate' per iniziare."
