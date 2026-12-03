import streamlit as st
from pathlib import Path

RESOURCES = Path(__file__).resolve().parents[1] / "resources"
#页面配置
st.set_page_config(
    page_title="cxk",
    page_icon="🧊",
    #布局
    layout="wide",
    #控制侧边栏
    initial_sidebar_state="expanded",
    #菜单
    menu_items={
        'Get Help': 'https://docs.streamlit.io/',
        'Report a bug': "https://docs.streamlit.io/",
        'About': "这是一个streamlit入门网页!"
    }

)
#大标题
st.title("大标题")
st.header("一级标题")
st.subheader("二级标题")
#段落文字
st.write("全面制作人")
st.write("大家好")
st.write("我是蔡徐坤")
st.write("我喜欢唱跳rap篮球")
#图片
st.image(str(RESOURCES / "cxk.jpg"))
#音频
st.audio(str(RESOURCES / "鸡你太美.mp3"))
#视频
st.video(str(RESOURCES / "鸡你太美.mp4"))
#logo
st.logo(str(RESOURCES / "小黑子.jpg"))
#表格
cxk_date={
    "姓名":["鸡哥","宗主","坤哥"],
    "歌曲":["鸡你太美","情人","Deadman"],
    "节目":["练习生","奔跑吧"]
}
st.table(cxk_date)
#输入框
#普通输入框
name = st.text_input("请输入姓名")
st.write(f"您输入的姓名为：{name}")
#密码输入框
password = st.text_input("请输入密码",type="password")
st.write(f"您输入的密码为：{password}")
#单选按钮
gender = st.radio("请输入性别",["男","女","武装直升机","沃尔玛购物袋","小黑子"],4)
st.write(f"你选择的性别是：{gender}")
