from teo import create_app

app = create_app()

if __name__ == "__main__":
    from teo.knowledge.inventory import stop_scans

    try:
        # Keep the listening socket on the main thread during Ctrl+C.
        app.run(debug=True, use_reloader=False)
    finally:
        print("Stopping TEO. Waiting for active inventory requests to finish...", flush=True)
        stop_scans()
