import uvicorn


def main() -> None:
    uvicorn.run(
        "grafo_1.app:app",
        host="0.0.0.0",
        port=8003,
        reload=False,
        log_config=None,  # structlog maneja el logging
    )


if __name__ == "__main__":
    main()
