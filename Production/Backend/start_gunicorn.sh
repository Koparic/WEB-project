#!/bin/bash
gunicorn \
  --workers 4 \
  --bind 0.0.0.0:8000 \
  --worker-class geventwebsocket.gunicorn.workers.GeventWebSocketWorker \
  main:app