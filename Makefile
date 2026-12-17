server:
	uvicorn app.main:app --host 192.168.1.95 --port $(PORT) --reload

converters:
	uvicorn backend.main:app --host 192.168.1.95 --port $(PORT) --reload

show_pck:
	 python -m pip show $(PCK)

update_pip:
	python -m pip install --upgrade pip

install:
	pip install -r requirements.txt

create_venv:
	py -3.13 -m venv .venv

remove_venv:
	rm -rf .venv
