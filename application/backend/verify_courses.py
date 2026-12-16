import os, secrets, tempfile, json, urllib.request, urllib.error, threading, time
from pathlib import Path
import uvicorn


tmp=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///"+Path(tmp.name).as_posix()+"/demo.db", SECRET_KEY=secrets.token_hex(32), ENABLE_DOCS="true")
from app.main import app, Base, engine
from app.core.dependencies import require_student,require_admin
from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models import User

Base.metadata.create_all(engine)
with SessionLocal.begin() as db:
    for role in ("student","admin"):
        db.add(User(username=role,full_name=role,role=role,password_hash=hash_password("demo")))

from app.models import Course
with SessionLocal.begin() as db:
    for i in range(1,4):
        db.add(Course(code=f"IT30{i}",name=f"Demo {i}",credits=3,capacity=1,schedule="Demo"))
    db.add(User(username="student2",full_name="Student 2",role="student",password_hash=hash_password("demo")))

server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=0,log_level="error",proxy_headers=False))
worker=threading.Thread(target=server.run,daemon=True)
worker.start()
for _ in range(120):
    if server.started: break
    time.sleep(.05)
base="http://127.0.0.1:"+str(server.servers[0].sockets[0].getsockname()[1])
def call(path, status, token="", data=None, method=None):
    req=urllib.request.Request(base+path,method=method or ("POST" if data else "GET"))
    if token: req.add_header("Authorization","Bearer "+token)
    if data:
        req.add_header("Content-Type","application/json")
        req.data=json.dumps(data).encode()
    try: res=urllib.request.urlopen(req,timeout=6)
    except urllib.error.HTTPError as exc: res=exc
    print(path, res.code)
    assert res.code==status
    return json.load(res)
try:
    courses="/api/courses"
    reg="/api/registrations"
    a,b,c=[call("/api/auth/login",200,data=dict(username=n,password="demo"))["access_token"]
           for n in ("student","student2","admin")]
    call(courses,401)
    call(courses,403,c)
    call(courses+"?page=0",400,a)
    assert call(courses+"?page=2&page_size=2",200,a)["items"][0]["code"]=="IT303"
    item=call(courses+"?q=it301",200,a)["items"][0]
    assert call(courses+"/1",200,a)==item
    call(courses+"/99",404,a)
    call(reg,404,a,{"course_id":999})
    call(reg,400,a,{"course_id":1,"user_id":2})
    data={"course_id":1}
    call(reg,403,c,data)
    receipt=call(reg,201,a,data)
    call(reg,409,a,data)
    call(reg,409,b,data)
    assert call(reg+"/me",200,a)["items"][0]["course"]["registered"]==1
    assert not call(reg+"/me",200,b)["items"]
    url=reg+"/"+str(receipt["id"])
    call(url,404,b,method="DELETE")
    call(url,200,a,method="DELETE")
    call(url,404,a,method="DELETE")
    assert call(courses+"/1",200,a)["registered"]==0
    call(reg,201,b,data)
    print("OK")
finally:
    server.should_exit=True
    worker.join(4)
    engine.dispose()
    tmp.cleanup()
