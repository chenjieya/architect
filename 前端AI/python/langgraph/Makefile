.PHONY: debug dev

debug:
	# langgraph dev --debug-port 5678
	uv run langgraph dev --host 0.0.0.0 --port 80 --debug-port 5678

dev:
	# langgraph dev --port 2025
	uv run langgraph dev --allow-blocking --host 0.0.0.0 --port 80
