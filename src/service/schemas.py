from pydantic import Json, BaseModel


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


class DataStory(BaseModel):
    datastory_id: str
    datastory_title: str
    datastory_file: str


from enum import Enum

class ResourceType(str, Enum):
    images = "images"
    audio = "audio"
    video = "video"
    queries = "queries"



   