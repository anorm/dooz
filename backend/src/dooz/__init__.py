def main() -> None:
    import uvicorn

    uvicorn.run("dooz.app:app", port=8080, reload=True)
