import uvicorn


def main() -> None:
    uvicorn.run(
        "grafo_0.app:app",
        host="0.0.0.0",
        port=8002,
        reload=False,
        log_config=None,  # structlog maneja el logging
    )


if __name__ == "__main__":
    main()
