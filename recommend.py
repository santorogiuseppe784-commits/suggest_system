# -*- coding: utf-8 -*-
"""
视频推荐系统后端 - 处理真实数据
基于用户偏好和B站排行榜数据推荐视频
"""

import csv
import json
import os
import random
from datetime import datetime

# 分区映射（将相似分区合并）
CATEGORY_MAP = {
    '动画': ['动画', 'MAD·AMV', 'MMD·3D', '音MAD', '人力VOCALOID'],
    '游戏': ['手机游戏', '网络游戏', '单机游戏', '电子竞技'],
    '音乐': ['音乐', '音乐现场', '音乐视频', '翻唱', 'VOCALOID·UTAU', '原创音乐', '演奏'],
    '生活': ['日常', '手工', '绘画', '运动健身', '美食', '动物圈', '宠物', '三农', '野生技术协会'],
    '科技': ['科技', '数码', '机械', '汽车', '科学科普', '社科人文', '演讲·公开课'],
    '影视': ['影视', '影视杂谈', '影视配音', '电影', '电视剧'],
    '娱乐': ['娱乐', '娱乐杂谈', '搞笑', '小剧场', '鬼畜调教'],
    '舞蹈': ['宅舞', '三次元舞蹈', '舞蹈'],
    '时尚': ['时尚', '美妆', '服饰', 'cosplay'],
    '知识': ['人文历史', '校园生活', '知识', '公开课'],
    '国创': ['国产原创相关', '国创', '番剧']
}

# 题目配置（10个问题）
QUESTIONS = [
    {
        'question': '你更喜欢哪种类型的视频内容？',
        'options': [
            {'value': '1', 'text': '搞笑娱乐 - 轻松一笑释放压力', 'weight': {'娱乐': 3, '搞笑': 3}},
            {'value': '2', 'text': '知识学习 - 涨姿势get新技能', 'weight': {'知识': 3, '科技': 2}},
            {'value': '3', 'text': '情感共鸣 - 触动心灵的内容', 'weight': {'生活': 2, '音乐': 2}},
            {'value': '4', 'text': '视觉享受 - 精美制作与特效', 'weight': {'动画': 3, '舞蹈': 2}}
        ]
    },
    {
        'question': '你看视频更在意什么？',
        'options': [
            {'value': '1', 'text': '播放量高 - 大家都爱看', 'weight_field': 'views'},
            {'value': '2', 'text': '点赞投币多 - 质量有保障', 'weight_field': 'likes_coins'},
            {'value': '3', 'text': '收藏数多 - 值得回看', 'weight_field': 'favorites'},
            {'value': '4', 'text': '弹幕评论多 - 互动热闹', 'weight_field': 'danmaku_reply'}
        ]
    },
    {
        'question': '你喜欢多长的视频？',
        'options': [
            {'value': '1', 'text': '短视频 - 1-3分钟快速浏览'},
            {'value': '2', 'text': '中视频 - 5-15分钟适中'},
            {'value': '3', 'text': '长视频 - 15分钟以上深度内容'},
            {'value': '4', 'text': '都可以 - 来者不拒'}
        ]
    },
    {
        'question': '你喜欢哪个时段的视频？',
        'options': [
            {'value': '1', 'text': '新番速递 - 最新最热门的', 'new_weight': 3},
            {'value': '2', 'text': '经典老番 - 经过时间检验的', 'old_weight': 2},
            {'value': '3', 'text': '无所谓 - 内容好就行'}
        ]
    },
    {
        'question': '你更喜欢哪种创作者？',
        'options': [
            {'value': '1', 'text': '大UP主 - 粉丝多制作精良'},
            {'value': '2', 'text': '中UP主 - 质量稳定'},
            {'value': '3', 'text': '新人UP主 - 充满创意'}
        ]
    },
    {
        'question': '你更喜欢哪种风格？',
        'options': [
            {'value': '1', 'text': '剧情向 - 有故事有情节', 'style': '剧情'},
            {'value': '2', 'text': '技术向 - 展示硬实力', 'style': '技术'},
            {'value': '3', 'text': '情感向 - 引起共鸣', 'style': '情感'},
            {'value': '4', 'text': '娱乐向 - 纯放松解压', 'style': '娱乐'}
        ]
    },
    {
        'question': '你更喜欢什么题材？',
        'options': [
            {'value': '1', 'text': '游戏相关 - 游戏实况攻略', 'prefer': '游戏'},
            {'value': '2', 'text': '动画漫画 - ACG相关内容', 'prefer': '动画'},
            {'value': '3', 'text': '生活日常 - 真实接地气', 'prefer': '生活'},
            {'value': '4', 'text': '知识科技 - 科技数码学习', 'prefer': '科技'}
        ]
    },
    {
        'question': '你更看重视频的什么？',
        'options': [
            {'value': '1', 'text': '创意程度 - 想法独特'},
            {'value': '2', 'text': '制作水平 - 画面精良'},
            {'value': '3', 'text': '内容价值 - 有用有收获'},
            {'value': '4', 'text': '情绪价值 - 开心感动'}
        ]
    },
    {
        'question': '你更喜欢什么节奏？',
        'options': [
            {'value': '1', 'text': '快节奏 - 信息密度高'},
            {'value': '2', 'text': '慢节奏 - 轻松舒缓'},
            {'value': '3', 'text': '张弛有度 - 恰到好处'}
        ]
    },
    {
        'question': '你对弹幕互动的看法？',
        'options': [
            {'value': '1', 'text': '必须有弹幕 - 热闹有趣', 'danmaku_weight': 3},
            {'value': '2', 'text': '无所谓 - 有没有都看', 'danmaku_weight': 1},
            {'value': '3', 'text': '最好没有 - 安静看内容', 'danmaku_weight': 0}
        ]
    }
]


def load_video_data():
    """从CSV加载视频数据"""
    videos = []
    data_dir = 'data'
    
    # 优先使用日排行数据
    data_file = os.path.join(data_dir, 'bilibili_ranking_日排行_20260505.csv')
    
    if not os.path.exists(data_file):
        print(f"数据文件不存在: {data_file}")
        return videos
    
    with open(data_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 转换数据类型
            row['播放量'] = int(row.get('播放量', 0))
            row['点赞数'] = int(row.get('点赞数', 0))
            row['投币数'] = int(row.get('投币数', 0))
            row['收藏数'] = int(row.get('收藏数', 0))
            row['弹幕数'] = int(row.get('弹幕数', 0))
            row['评论数'] = int(row.get('评论数', 0))
            row['分享数'] = int(row.get('分享数', 0))
            row['综合得分'] = int(row.get('综合得分', 0))
            row['排名'] = int(row.get('排名', 0))
            videos.append(row)
    
    return videos


def get_user_category_score(user_categories, video_category):
    """计算用户偏好与视频分区的匹配分数"""
    score = 0
    
    # 直接匹配
    if video_category in user_categories:
        return 1000
    
    # 模糊匹配
    for user_cat, related_cats in CATEGORY_MAP.items():
        if user_cat in user_categories:
            if video_category in related_cats:
                score += 500
                break
    
    return score


def recommend_videos(user_selections, videos, top_n=10):
    """
    根据用户选择推荐视频
    
    Args:
        user_selections: dict, 包含以下键:
            - categories: list, 用户选择的分区
            - answers: list, 用户10个问题的答案
        videos: list, 视频数据列表
        top_n: int, 推荐视频数量
    
    Returns:
        list: 推荐视频列表
    """
    categories = user_selections.get('categories', [])
    answers = user_selections.get('answers', [])
    
    if not videos or not categories:
        # 如果没有选择，返回热门视频
        return videos[:top_n]
    
    scored_videos = []
    
    for video in videos:
        score = 0
        
        # 1. 分区匹配分���
        video_category = video.get('分区', '')
        score += get_user_category_score(categories, video_category)
        
        # 2. 数据偏好分数
        if len(answers) > 1 and answers[1]:
            answer = answers[1]
            views = video.get('播放量', 0)
            likes = video.get('点赞数', 0)
            coins = video.get('投币数', 0)
            favorites = video.get('收藏数', 0)
            danmaku = video.get('弹幕数', 0)
            reply = video.get('评论数', 0)
            
            if answer == '1':  # 播放量
                score += min(views / 10000, 500)
            elif answer == '2':  # 点赞投币
                score += min((likes + coins) / 1000, 500)
            elif answer == '3':  # 收藏
                score += min(favorites * 0.5, 500)
            elif answer == '4':  # 弹幕
                score += min(danmaku * 0.1 + reply * 0.1, 500)
        
        # 3. 时间偏好
        if len(answers) > 3 and answers[3]:
            if answers[3] == '1':
                score += 200  # 偏好新内容
            elif answers[3] == '2':
                score += 100  # 偏好经典
        
        # 4. 内容偏好
        if len(answers) > 6 and answers[6]:
            prefer = answers[6]
            if prefer == '1' and '游戏' in video_category:
                score += 300
            elif prefer == '2' and ('动画' in video_category or 'MAD' in video_category):
                score += 300
            elif prefer == '3' and '日常' in video_category:
                score += 300
            elif prefer == '4' and ('科技' in video_category or '数码' in video_category):
                score += 300
        
        # 5. 弹幕偏好
        if len(answers) > 9 and answers[9]:
            danmaku_weight = int(answers[9])
            danmaku = video.get('弹幕数', 0)
            score += danmaku * 0.01 * danmaku_weight
        
        # 6. 基础热度分数
        views = video.get('播放量', 0)
        likes = video.get('点赞数', 0)
        coins = video.get('投币数', 0)
        favorites = video.get('收藏数', 0)
        
        # 综合热度
        heat = (views * 0.1 + likes * 0.5 + coins * 0.8 + favorites * 1.0) / 10000
        score += min(heat, 300)
        
        # 7. 排名加成
        rank = video.get('排名', 0)
        if rank <= 10:
            score += 200
        elif rank <= 30:
            score += 100
        elif rank <= 50:
            score += 50
        
        scored_videos.append((score, video))
    
    # 按分数排序
    scored_videos.sort(key=lambda x: x[0], reverse=True)
    
    # 返回Top N
    return [video for _, video in scored_videos[:top_n]]


def export_recommend_data():
    """导出推荐系统需要的数据"""
    videos = load_video_data()
    
    # 提取所有唯一分区
    categories = set()
    for video in videos:
        categories.add(video.get('分区', ''))
    
    # 导出分区列表
    with open('suggest_system/categories.json', 'w', encoding='utf-8') as f:
        json.dump(sorted(list(categories)), f, ensure_ascii=False, indent=2)
    
    # 导出视频数据（简化版）
    simple_videos = []
    for video in videos[:50]:
        simple_videos.append({
            'title': video.get('视频标题', ''),
            'bvid': video.get('BV号', ''),
            'up': video.get('UP主', ''),
            'category': video.get('分区', ''),
            'views': video.get('播放量', 0),
            'likes': video.get('点赞数', 0),
            'coins': video.get('投币数', 0),
            'favorites': video.get('收藏数', 0),
            'danmaku': video.get('弹幕数', 0),
            'reply': video.get('评论数', 0),
            'url': video.get('视频链接', '')
        })
    
    with open('suggest_system/videos.json', 'w', encoding='utf-8') as f:
        json.dump(simple_videos, f, ensure_ascii=False, indent=2)
    
    print(f"已导出 {len(categories)} 个分区")
    print(f"已导出 {len(simple_videos)} 个视频数据")


if __name__ == "__main__":
    export_recommend_data()