import streamlit as st
import os
from pathlib import Path
from openai import OpenAI

#大标题
st.title("AI智能伴侣")
st.header("欢迎使用AI智能伴侣")

#logo
st.logo(str(Path(__file__).resolve().parents[1] / "resources" / "小黑子.jpg"))


#与AI交互的客户端
client = OpenAI(api_key=os.environ.get('DEEPSEEK_API_KEY'),base_url="https://api.deepseek.com")

#系统提示词
system_prompt = "你还一条大肥鱼，爱吃大米饭"

#初始化聊天信息
if 'messages' not in st.session_state:
    st.session_state.messages = []

#展示聊天信息
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])


#页面配置
st.set_page_config(
    page_title="AI智能伴侣",
    page_icon="🤖",
    #布局
    layout="wide",
    #控制侧边栏
    initial_sidebar_state="expanded",
    #菜单
    menu_items={}

)



#消息输入框
prompt = st.chat_input("请输入您的问题")
if prompt:#自动转化布尔值，如果字符非空，则为Ture
    st.chat_message("user").write(prompt)
    print("------AI回复",prompt)
    #添加用户消息到会话状态
    st.session_state.messages.append({"role": "user", "content": prompt})
    #调用AI大模型
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        stream=False,
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}},
    )

    #输出大模型返回结果
    print("--------大模型返回结果",response.choices[0].message.content)
    st.chat_message("assistant").write(response.choices[0].message.content)
    #添加AI回复消息到会话状态
    st.session_state.messages.append({"role": "assistant", "content": response.choices[0].message.content})

