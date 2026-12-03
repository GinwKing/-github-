"""
路径写法：
    相对路径：从当前文件所在目录查找
            ，：当前目录
            ..：上一级文件目录

    绝对路径：从根目录查找，文件目录的完整位置
            注意：字符串中反斜杠代表转义字符，要用//表示反斜杠
操作模式：
    r：只读，指针在文件开头
    w：只写，从头开始写，如果文件存在则覆盖，如果文件不存在则创建
    a：追加，如果文件存在则在末尾追加，如果文件不存在则创建
    x：独占创建，如果文件存在则报错，如果文件不存在则创建

"""
#读文件
#1.打开文件
f = open("resources/1.txt","r",encoding="utf-8")

#2.读取文件内容
# content = f.read()
# print(content)

content_list = f.readlines()
for line in content_list:
    print(line.strip())

#3.关闭文件
f.close()

#写文件

# 1.打开文件
with open("resources/1.txt","a",encoding="utf-8") as f:
    # 2.写入文件内容
    f.write("迎面走来等你让我蠢蠢欲动\n")
    f.write("你是我是你的谁\n")
