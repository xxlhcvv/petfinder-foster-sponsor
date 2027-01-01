.PHONY: setup data train demo test notebook serve clean

VENV=.venv/bin/python

setup:
	python3 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt

data:
	$(VENV) scripts/generate_synthetic.py --n 2000 --out data/synthetic/train_synth.csv
	$(VENV) scripts/generate_synthetic.py --n 500 --out data/synthetic/demo_pets.csv --demo --seed 7

train: data
	$(VENV) scripts/train.py --data data/synthetic/train_synth.csv --mode synthetic
	$(VENV) scripts/export_demo.py --data data/synthetic/demo_pets.csv --n 120

demo: train
	@echo "Demo at http://localhost:8000/ (web/)"
	cd web && python3 -m http.server 8000

test:
	$(VENV) -m pytest tests/ -q

notebook:
	$(VENV) scripts/build_notebook.py

clean:
	rm -rf outputs web/public/data/pets.json web/public/data/metrics.json __pycache__ src/__pycache__ tests/__pycache__
