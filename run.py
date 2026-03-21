import uvicorn

if __name__ == '__main__':
    uvicorn.run(app="app.main:app", host="127.0.0.1", port=6070, reload=True)