from pydantic import BaseModel, ConfigDict, Field, EmailStr
from datetime import datetime

class UserBase(BaseModel):
    username:str = Field(min_length=3, max_length=50)
    email:EmailStr = Field(max_length=100)


class UserCreate(UserBase):

    password : str = Field(min_length=8, max_length=30)


class UserPublic(BaseModel):
    model_config= ConfigDict(from_attributes=True)
    #reads data from attributes, not only from the model
    #exemple for image_path that is not a column in our users tabel
    #but we can read, since from_attributes=True

    id : int
    username: str
    image_file :str | None
    image_path : str 

class UserPrivate(UserPublic):
    email:EmailStr    
    
class UserUpdate(BaseModel):
    username:str |None = Field(default = None, min_length=3, max_length=50)
    email:EmailStr | None = Field( default = None, max_length=100)

class Token(BaseModel):
    access_token :str
    token_type :str
    
class PostBase(BaseModel):
    title:str =Field(min_length=3, max_length=50)
    content:str=Field(min_length=3, max_length=400)

class PostCreate(PostBase):
    pass


class PostUpdate(BaseModel):
    title: str|None =Field(default= None ,min_length=3, max_length=50)
    content : str|None=Field(default = None ,min_length=3, max_length=50)


class PostResponse(PostBase):
    model_config= ConfigDict(from_attributes=True)
    id : int
    user_id:int
    date_posted: datetime
    author:UserPublic

class PaginatedPostsResponse(BaseModel):
    posts : list[PostResponse]
    total : int
    skip : int
    limit : int
    has_more : bool


## Password Reset Schemas
class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(max_length=120)


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


