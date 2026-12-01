import json
from typing import Union, Annotated
import uvicorn
from fastapi import FastAPI, File, Form, UploadFile, HTTPException, Depends, Body, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from fastapi_offline import FastAPIOffline

from auth import router as auth_router
from starlette.requests import Request
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from ds_template import template
import os
# from os.path import exists
from functions import (
    getNewId, createDataStoryFolder, removeFromDB,
    deleteDataStoryFolder,getDataStory, getDataStorySettings, fs_tree_to_dict,
    tooManyStories, createDataFolder, set_status, createDataStoriesDB, getDataStoriesDB,
    getListUUIDs, updateModifiedDate, saveDataStory, uri_validator, get_setting_users, add_user_rights, revoke_user_rights, get_rights,
    save_user_rights_str, get_item_rights, get_message, datastory_exists_in_db)
from schemas import (UrlType, SettingStatus, StatusSummary, PublicationStatus, UserRights, DataStory, ResourceType)
from dependencies import authenticated_user
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from config import DATA_LOCATION, ds_app_url, DEV_MODE, PORT
from pathlib import Path
from uuid import UUID
from enum import Enum


import os

app = FastAPI()
# app = FastAPIOffline()

app.add_middleware(SessionMiddleware, secret_key='dkhkajhdlkhdkkk')
app.add_middleware(CORSMiddleware, allow_origins=[ds_app_url], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])
app.include_router(auth_router)


@app.post("/check_url")
def check_url(data: UrlType):
    result = uri_validator(data.url)
    return {"status": result}


###### SETTINGS ########

## GET SETTINGS status and rights
## Only status (publication status) with values 'P' (published) or 'D' (Draft)

@app.get("/get_settings")
async def settings_legacy(ds: str):
    return getDataStorySettings(ds)
##
# GET - Get complete story settings, status and rights, ask why the rights here, is it used somewhere? Should the endpoint be @app.get("/datastories/{ds}/settings/ ?
@app.get("/datastories/{ds}/settings/status/", response_model=StatusSummary)
async def get_story_settings(ds: str):
    # Return  settings status, title, uuid, rights
    return getDataStorySettings(ds)


## SET SETTINGS
## Change status (publication status) with values 'P' (published) or 'D' (Draft)

@app.post('/set_settings')
def set_settings_legacy(data: SettingStatus):
    result = set_status(data.id, data.status)
    return result
##
# PUT - Update story status/visibility, no change of rights here
@app.put("/datastories/{ds}/settings")
async def update_story_status(data: SettingStatus):
    result = set_status(data.id, data.status)
    return result



@app.get("/get_setting_users")
def setting_users_legacy(ds: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    status = get_auth_status(userdata)
    result = get_setting_users(ds, status["eppn"])
    return result
###
# GET - Get users who can be added to this story (for settings UI)
@app.get("/datastories/{ds}/settings/available-users")
async def get_available_users_for_story(ds: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    # Return list of users who aren't already in this story
    status = get_auth_status(userdata)
    result = get_setting_users(ds, status["eppn"])
    return result

###### USER RIGHTS #####


# GET - Get specific user's rights for a story  
# @app.get("/datastories/{ds}/rights/{eppn}")
# def get_user_rights(ds: str, eppn: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
#     # Return specific user's rights
#     status = get_auth_status(userdata)
#     if status["logged_in"] == "yes":
#         rights = get_rights(ds, eppn)
#         return rights[0] if rights else {"rights": "-----"}
#     return {"rights": "-----"}

### SET USER RIGHTS FOR A STORY

@app.post("/save_user_rights")
async def save_user_rights_LEGACY(data: UserRights, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    #data = await request.json()
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        save_user_rights_str(data.uuid, data.eppn, data.rights)
    return {"status": "OK"}
###
# PUT - Set user rights for a story (update)
@app.put("/datastories/{ds}/rights/{eppn}")
async def update_user_rights(ds: str, eppn: str, rights_data: dict, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    # Update specific user's rights
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        save_user_rights_str(ds, eppn, rights_data.get("rights", "-----"))
    return {"status": "OK"}

### INSERT USER RIGHTS FOR A STORY (add)

@app.get("/add_user_rights")
def add_rights_LEGACY(ds: str, eppn: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        add_user_rights(ds, eppn)
    return {"status": "OK"}
###
# PUT - Set user rights for a story
@app.put("/datastories/{ds}/rights/{eppn}")
def add_User_Rights(ds: str, eppn: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    # Update specific user's rights
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        add_user_rights(ds, eppn)
    return {"status": "OK"}


### REMOVE USER RIGHT FOR A STORY

@app.get("/revoke_user_rights")
def revoke_rights_LEGACY(ds: str, eppn: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        revoke_user_rights(ds, eppn)
    return {"status": "OK"}
###
# DELETE - Remove user access to story
@app.delete("/datastories/{ds}/rights/{eppn}")
def remove_user_rights(ds: str, eppn: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    # Remove user's access completely
    status = get_auth_status(userdata)
    if status["logged_in"] == "yes":
        revoke_user_rights(ds, eppn)
    return {"status": "OK"}


###### DATA STORIES #######

# sqllite database needed for list generation 
@app.get("/datastories")
async def get_DataStories(userdata: Annotated[dict | None, Depends(authenticated_user)]):
    status = 'OK'
    # print('hier')
    auth_status = get_auth_status(userdata)
    structure = getDataStoriesDB(auth_status)
    message = get_message()
    response = {"status": status, "auth": auth_status, "structure": structure, "message": message}
    # print(json.dumps(response, indent=4, ensure_ascii=False))
    return response


# a datastory is a complete json file, no need the parse the structure
@app.get("/datastories/{ds}")
async def get_datastory(ds: str, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    datastory = {}
    uuid = ds

    listUUIDS = getListUUIDs()
    # print(listUUIDS)
    if uuid not in listUUIDS:
        raise HTTPException(
            status_code=404,
            detail="UUID not available"
        )

    status = get_auth_status(userdata)
    status["rights"] = get_item_rights(uuid, status)
    #print('uuid', uuid)
    if not uuid:
        status = 'INVALID REQUEST, NO UUID'

    else:
        datastory = getDataStory(uuid) # kan empty zijn

    response = {"status": status, "datastory": datastory}
    return response


@app.post("/datastories")
def create_new_datastory(userdata: Annotated[dict | None, Depends(authenticated_user)]):
    user_status = get_auth_status(userdata)
    max = 100 # maximaal 100 datastories
    if tooManyStories(max) or user_status["logged_in"] == "no":
        response = {"status": 'ff aan de rem getrokken'}
        return response

    id = getNewId(user_status)
    status = createDataStoryFolder(id, template)
    if status == True:
        # stringie = 'I created something new! De unieke id is: ' + str(id)
        response = {"datastory_id": id}
        return response

# DELETE a DATASTORY rewritten again in proper REST added authentication

@app.delete("/datastories/{ds}")
def delete_Datastory(ds: UUID, userdata: Annotated[dict | None, Depends(authenticated_user)]):
    ds_str = str(ds)

    listUUIDS = getListUUIDs()
    # print(listUUIDS)
    if ds_str not in listUUIDS:
        raise HTTPException(
            status_code=404,
            detail="UUID not available"
        )

    if not deleteDataStoryFolder(ds_str):
        raise HTTPException(
            status_code=404,
            detail="Data story not found"
        )
    removeFromDB(ds_str)
    return {
        "status": "OK",
        "uuid": ds_str
    }

# UPDATE a DATASTORY

@app.put("/datastories/{ds}")
async def update_DataStory(ds:UUID, request: Request):
    data = await request.json()
    # datastory_id = data["datastory_id"]
    datastory_id = str(ds)
    datastory_title = data["datastory_title"]
    datastory = data["datastory_file"]

    # Bestaat de datastory?
    listUUIDS = getListUUIDs()

    if not datastory_id in listUUIDS:
        raise HTTPException(
            status_code=404,
            detail="Datastory not found"
        )

    # print(json.dumps(datastory, indent=4, ensure_ascii=False))
    # even if you save one element from one block in the interface, the whole datastory is saved as a json structure

    saveDataStory(datastory_id, datastory)
    updateModifiedDate(datastory_id, datastory_title)

    return {"status": "OK"}

# ALLOWED_EXTENSIONS = set(['txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif'])

# def allowed_file(filename):
# 	return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# @app.get('/login', methods = ["GET"])
# def login():
#     session['logged_in'] = "yes"
#     session['user'] = "Rob Zeeman"
#     return(jsonify({"status": "ok", "logged_in": session.get('logged_in')}))

# Question worden de uuid's gemaakt aan de client kant? Nee. Bij de eerste datastory create_new

@app.post("/datastories/{datastory_id}/resources")
async def upload_resource(datastory_id: UUID, file: UploadFile = File(...)):
    datastory_id_str = str(datastory_id)

    # Bestaat de datastory?
    listUUIDS = getListUUIDs()

    if not datastory_id_str in listUUIDS:
        raise HTTPException(
            status_code=404,
            detail="Datastory not found"
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    filename = os.path.basename(file.filename)
    content_type = file.content_type or ""

    resources = os.path.join(DATA_LOCATION,datastory_id_str,"resources")

    if content_type.startswith("image/"):
        store = os.path.join(resources, "images")
    elif content_type.startswith("audio/"):
        store = os.path.join(resources, "audio")
    elif content_type.startswith("video/"):
        store = os.path.join(resources, "video")
    else:
        raise HTTPException(
            status_code=415,
            detail="Unsupported media type"
        )
    print('store', store)
    os.makedirs(store, exist_ok=True)

    filepath = os.path.join(store, filename)

    with open(filepath, "wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)

    return {
        "status": "OK",
        "filename": filename,
        "content_type": content_type,
        "url": f"/resources/{datastory_id}/images/{filename}"
    }


@app.get("/resources/{uuid}/{resourcetype}/{filename}")
async def resources(uuid: UUID, resourcetype: ResourceType, filename: str):
    BASEDIR = Path(DATA_LOCATION).resolve()
    # makes it a Path object

    # Non pydantic way
    # ALLOWED_RESOURCE_TYPES = {"images", "audio", "video", "queries"}
    # if resourcetype not in ALLOWED_RESOURCE_TYPES:
    #     raise HTTPException(status_code=400, detail="Invalid resource type")
    # een type/class/object van maken?

    rawpath = BASEDIR / str(uuid)  / 'resources' / str(resourcetype.value) / filename

    print(rawpath)
    # to let this overloading of the slash work, the Path object has to be first in the sequenze
    filepath = rawpath.resolve()
    print(filepath)
    # resolve make the path absolute if relative paths are in the rawpath

    # TODO mime-types? Or does send_file this..
    # TODO checks and balances maybe

    if not filepath.is_relative_to(BASEDIR):
        raise HTTPException(status_code=400, detail="Invalid path request") # or STATUS codes?  

    if not filepath.is_file():
        raise HTTPException(status_code=404, detail="File not found!")

    return FileResponse(filepath)





@app.get("/datastories/{ds}/resources/{resourcetype}/{filename}")
async def get_datastory_resource(ds: UUID, resourcetype: ResourceType, filename: str):
    base_dir = Path(DATA_LOCATION).resolve()
    
    # prevent simple directory traversal
    safe_filename = Path(filename).name
    if not safe_filename or safe_filename in (".", ".."):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Invalid filename"
        )

    file_path = (base_dir / str(ds) / "resources" / resourcetype.value / safe_filename).resolve()

    # Prevent directory traversal
    if not file_path.is_relative_to(base_dir):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access denied"
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Resource not found"
        )

    # 5. FastAPI automatically sets media type
    return FileResponse(path=file_path)



def get_auth_status(user):
    #return {"logged_in": "yes", "user": "Rob Zeeman", "eppn": "3cc036843bde09c86580da2d3d753a527d1e8bfa"}
    if "OIDC_CLIENT_ID" in os.environ:
        if user:
            return {"logged_in": "yes", "user": user.name, "eppn": user.user_id}
        return {"logged_in": "no", "user": "", "eppn": ""}
    else:
        return {"logged_in": "yes", "user": "Kayser Söze", "eppn": "666"}

if not DEV_MODE:
    app.mount("/", StaticFiles(directory="service/frontend", html=True), name="spa")

if __name__ == "__main__":
    uvicorn.run(
        'main:app',
        host='0.0.0.0',
        port=PORT,
        timeout_keep_alive=60,
        reload=DEV_MODE,
        log_level='INFO'.lower()
    ) 