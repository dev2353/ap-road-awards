run:
	python -m pipeline

sample:
	python -m pipeline --sample

test:
	python -m pytest -q

page-test:
	npm test
