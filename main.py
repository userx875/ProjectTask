"""Developer convenience entrypoint.

Run the API locally with:  python main.py
(equivalent to `uvicorn backend.app.main:app --reload`).
"""
import uvicorn


def main() -> None:
    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
