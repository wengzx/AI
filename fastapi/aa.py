from fastapi import FastAPI,Request
from pydantic import BaseModel
# from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount("/", StaticFiles(directory=".", html=True))

# app.add_middleware(
# CORSMiddleware,
# allow_origins=["*"],
# allow_credentials=True,
# allow_methods=["*"],
# allow_headers=["*"],
# )


@app.get("/")
async def root():
    return {"message": "Hello asdasd"}

@app.get("/ss")
async def main():
    return {"message": "Hello World"}

class Item(BaseModel):
    name: str
    description: str = None
    price: float
    tax: float = None



@app.post("//")
async def create_item(item: Item):
    return item

class User(BaseModel):
    username:str
    password:str

@app.post("/login/")
async def login_user(user: User):
    aa={"code":200,"message":"成功","data":{"access_token":"12345698","token_type":"Bearer"}}
    return aa


class Userinfo(BaseModel):
    token:str
    username:str

@app.post("/userinfo/")
async def login_user(user: Userinfo,request: Request):

    if  request.headers.get('Authorization')=="12345698":
        aa={"code":200,"message":"成功","data":{"username":user.username,"userinfo":"Bearer"}}
        return aa

    return user

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="8.0.0.0", port=8000)