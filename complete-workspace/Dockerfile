FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install networkx

ENV PYTHONPATH=/app

WORKDIR /app/bench-p02-context

CMD ["python", "run.py", "--adapter", "anvil.adapters.mine:Engine", "--mode", "deep"]