import json
# 写入json
user ={
    "name": "cxk",
    "age": 18,
    "gender": "男"
}
with open("resources/user.json","w",encoding="UTF-8")as f:
    # ensure_ascii默认为True，这里设置为False，表示不进行ascii编码
    # indent表示缩进
    json.dump(user,f,ensure_ascii = False,indent=2)
# 读取json
with open("resources/user.json", "r", encoding="UTF-8") as f:
    user = json.load(f)
    print(user)
    print(type(user))
