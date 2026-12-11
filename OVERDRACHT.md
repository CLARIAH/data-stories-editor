# OVERDRACHT

Overdrachts document mbt service veranderingen. Van webservice tot RESTservice.
Alle veranderingen hebben plaatsgevonden in de branch `dev-mvdp` Meer veiligheid, een REST interface, meer geannoteerd in de code.

Een overzicht van de API veranderingen staat beschreven in:

[FromWeb2RESTService.md](FromWeb2RESTService.md)

Bij het doornemen kwam ik erachter dat de update data story nog

Hieronder de service-files die veranderd zijn tov de eerste checkout van main.

    A       src/service/.env
    M       src/service/config.py
    M       src/service/functions.py
    M       src/service/main.py
    M       src/service/requirements.txt
    R050    src/service/request_types.py    src/service/schemas.py

Deze eventueel mergen met main. 

De `.env` en de `config.py` zijn aangepast tov mijn specifieke workflow. 
Misschien niet te mergen, onderaan `main.py` in het uvicorn start gedeelte, worden wel variabelen hieruit gebruikt. 

De `requirements.txt` heb ik aangepast voor `pytest` en `FastAPIOffline`. Misschien negeerbaar als je die niet gebruikt.

De **3 belangrijkste files** zijn. `main.py`, `functions.py` en `schemas.py` (voorheen `request_types.py`)

Mijn workflow was de stack starten met `./star-dev.sh`. Je kunt de SWAGGER API dan bekijken op:

http://localhost/docs

## ASYNC

Kijk nog even naar async of niet. Heb ik niet goed gedaan.

### How to Look at Those Two Endpoints

- **`update_DataStory`:** You currently use `async def` to call `await request.json()`. If you instead accept a Pydantic model or body parameter directly in a normal `def` function (for example, `payload: dict = Body(...)`), FastAPI parses the JSON body for you and runs the whole handler—including `saveDataStory(...)` and `updateModifiedDate(...)`—in the worker threadpool.
- **`upload_resource`:** Keeping `async def` is convenient because `UploadFile.read(...)` is an `async` method. However, once a chunk is read in memory, `os.makedirs(...)` and `with open(filepath, "wb")` still block the event loop briefly. For large uploads or heavy traffic, writing via a threadpool helper or making `upload_resource` a `def` endpoint and reading `file.file` (the underlying SpooledTemporaryFile) avoids blocking the event loop on disk writes.

### Rule of Thumb

- **Use `def`** when the endpoint calls synchronous functions (SQLite, `Path` checks, JSON file saves) and doesn't need `await`.
- **Use `async def`** when you genuinely `await` async operations (like `await file.read()`, `httpx.AsyncClient`, or async DB drivers)—and keep blocking calls out of the event loop when concurrency matters.