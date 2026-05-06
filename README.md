# B站视频智能推荐系统

基于Bilibili排行榜数据的视频推荐系统，通过用户偏好问卷推荐可能感兴趣的视频。

## 功能

- 分区选择（可多选）
- 10道偏好选择题（每道题可多选，包含"不确定"选项）
- 基于选择算法推荐视频

## 文件

- `index.html` - 推荐系统网页
- `recommend.py` - Python推荐算法
- `videos.json` - 视频数据
- `categories.json` - 分区列表

## 使用方法

直接用浏览器打开 `index.html` 即可使用推荐系统。

## 视频数据来源

Bilibili官方API排行榜数据