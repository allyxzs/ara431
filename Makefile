.PHONY: demo test serve grafico assets check

demo:
	./bin/ara431 demo

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

serve:
	./bin/ara431 serve

grafico:
	./bin/ara431 grafico

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara431 grafico /tmp/ara431-grafico.svg
	diff assets/grafico.svg /tmp/ara431-grafico.svg
