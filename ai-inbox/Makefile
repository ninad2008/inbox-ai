.PHONY: setup run install test clean

setup:
	cd backend && python -m venv venv
	cd backend && source venv/bin/activate && pip install -r requirements.txt
	cd frontend && npm install

run-backend:
	cd backend && source venv/bin/activate && uvicorn app.main:app --reload

run-frontend:
	cd frontend && npm run dev

run-docker:
	docker-compose up --build

test:
	cd backend && source venv/bin/activate && pytest

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf backend/venv frontend/node_modules