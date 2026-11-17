from pydantic import Json, BaseModel
from enum import Enum

class UrlType(BaseModel):
    url: str


class UserRights(BaseModel):
    uuid: str
    eppn: str
    rights: str


class StatusSummary(BaseModel):
    status: str
    title: str
    uuid: str
    rights: list[UserRights]


class SettingStatus(BaseModel):
    status: str
    id: str


class PublicationStatus(str, Enum):
    P = "P"
    D = "D"


class DataStory(BaseModel):
    datastory_id: str
    datastory_title: str
    datastory_file: str



class ResourceType(str, Enum):
    images = "images"
    audio = "audio"
    video = "video"
    queries = "queries"



   