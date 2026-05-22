#!/bin/bash

export PYTHONPATH=".."

python run.py \
  --adapter anvil.adapters.mine:Engine \
  --mode deep \
  --out report.json