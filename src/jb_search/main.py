import uvicorn


def app() -> None:
    uvicorn.run(
        "jb_search.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    app()
