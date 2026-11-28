run:
	python3 parts/rules.py
pin:
	python3 parts/rules.py > runs/rules.out
test:
	python3 -m pytest -q
