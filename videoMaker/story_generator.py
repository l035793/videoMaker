import json
import random
import sys
import re
from typing import Optional
from exceptions import StoryGenerationError, ValidationError
from logger import setup_logger

logger = setup_logger()

# 常用中文名字库
CHINESE_NAMES = {
    "female": ["秀英", "桂兰", "淑珍", "秀兰", "丽华", "凤英", "秀芳", "桂英", "淑英", "玉兰"],
    "male": ["建国", "建军", "志强", "志刚", "国强", "国庆", "建华", "建平", "志明", "志伟", "国栋", "建伟"],
    "young_female": ["小雨", "小雪", "晓婷", "晓丽", "雨婷", "雨欣", "欣怡", "欣然", "思琪", "思雨"],
    "young_male": ["小明", "小强", "晓东", "晓峰", "志远", "志豪", "俊杰", "俊宇", "浩然", "浩宇", "子轩", "宇轩"]
}

# 常用地名
CHINESE_PLACES = ["北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "武汉", "西安", "南京"]


def replace_placeholders(content: str) -> str:
    """
    替换故事中的占位符为真实的名字和地点
    
    支持的占位符：
    - [NAME_N]: 人名占位符，N可以是任意正整数
      * NAME_1: 主角（默认女性）
      * NAME_2: 根据内容智能判断（婆婆/女儿→女性，儿子/老伴→男性）
      * NAME_3: 根据内容智能判断（儿子/老公→男性，女儿/老婆→女性）
      * NAME_4: 根据内容智能判断（男朋友→男性，女朋友→女性）
      * NAME_5+: 随机分配性别
    - [PLACE_N]: 地点占位符，N可以是任意正整数
    
    Args:
        content: 包含占位符的故事内容
        
    Returns:
        替换后的故事内容（所有占位符被替换为真实的中文名字和地点）
    """
    # 生成随机名字（避免重复）
    used_names = set()
    
    def get_unique_name(name_type: str = "female") -> str:
        """获取不重复的名字"""
        available_names = [n for n in CHINESE_NAMES.get(name_type, CHINESE_NAMES["female"]) if n not in used_names]
        if not available_names:
            # 如果所有名字都用完了，重置
            used_names.clear()
            available_names = CHINESE_NAMES.get(name_type, CHINESE_NAMES["female"])
        name = random.choice(available_names)
        used_names.add(name)
        return name
    
    # 替换名字占位符
    name_pattern = re.compile(r'\[NAME_(\d+)\]')
    name_matches = name_pattern.findall(content)
    name_map = {}
    
    for i, match in enumerate(sorted(set(name_matches))):
        # 根据序号选择名字类型
        match_num = int(match)
        if match_num == 1:
            # 主角通常是中老年女性
            name_type = "female"
        elif match_num == 2:
            # 第二个角色根据内容判断
            if "婆婆" in content or "女儿" in content or "母亲" in content or "妈妈" in content:
                name_type = "female"
            elif "儿子" in content or "老伴" in content or "父亲" in content or "爸爸" in content:
                name_type = "male"
            else:
                name_type = random.choice(["female", "male"])
        elif match_num == 3:
            # 第三个角色（儿子、老公、男朋友等）
            if "儿子" in content or "老公" in content or "丈夫" in content or "男朋友" in content:
                name_type = "male"
            elif "女儿" in content or "老婆" in content or "妻子" in content or "女朋友" in content:
                name_type = "female"
            else:
                name_type = random.choice(["female", "male"])
        elif match_num == 4:
            # 第四个角色
            name_type = random.choice(["female", "male"])
        else:
            # 其他角色随机
            name_type = random.choice(["female", "male"])
        
        name_map[f"[NAME_{match}]"] = get_unique_name(name_type)
    
    # 替换地点占位符
    place_pattern = re.compile(r'\[PLACE_(\d+)\]')
    place_matches = place_pattern.findall(content)
    place_map = {}
    
    used_places = set()
    for match in set(place_matches):
        available_places = [p for p in CHINESE_PLACES if p not in used_places]
        if not available_places:
            available_places = CHINESE_PLACES
        place = random.choice(available_places)
        used_places.add(place)
        place_map[f"[PLACE_{match}]"] = place
    
    # 执行替换
    result = content
    for placeholder, value in name_map.items():
        result = result.replace(placeholder, value)
    for placeholder, value in place_map.items():
        result = result.replace(placeholder, value)
    
    return result


STORY_TEMPLATES = {
    "逆袭爽文": [
        {
            "title": "婆婆逼我离婚，三年后她跪求我回家",
            "content": """我叫[NAME_1]，今年五十八了。三年前，我被婆婆[NAME_2]赶出了家门，说我这个儿媳妇配不上她儿子[NAME_3]。
            
那天，[NAME_2]指着我鼻子骂："你一个农村来的，凭什么住我[PLACE_1]的大房子？赶紧滚！"我当时眼泪都流干了，可[NAME_3]就站在旁边，一句话都不说。我心寒了，拎着行李箱就走了。
            
离开后，我回到老家[PLACE_2]，开了个小饭馆。我做菜手艺好，没多久生意就火了。一年后，我把小饭馆开成了连锁店，在[PLACE_1]开了三家分店。
            
前些天，[NAME_2]突然找上门来，膝盖一软就跪下了："[NAME_1]啊，我错了！[NAME_3]生意失败了，欠了一屁股债，现在连房子都要被收走了。你看在多年夫妻的份上，帮帮我们吧！"
            
我看着她，心里五味杂陈。当年她怎么对我的，我都记得清清楚楚。我淡淡地说："[NAME_2]，当年你说我配不上你儿子，现在怎么又来求我了？"
            
[NAME_2]哭得稀里哗啦："我当时眼瞎了，不识好人！求你了，就当可怜可怜[NAME_3]吧！"
            
我沉默了一会儿，说："我可以帮你们还债，但有个条件。"[NAME_2]忙说："什么条件都答应！"
            
我说："从今往后，我们两清。我不欠你们的，你们也别再来烦我。"说完，我给她转了五十万，够还债的了。
            
[NAME_2]拿着手机，愣在那里。她没想到，我会这么痛快地给钱，但也没想到，我会说得这么绝情。
            
其实啊，这些年我早就看开了。人啊，得靠自己。别人看不起你的时候，你就得争口气，让他们高攀不起！""",
            "keywords": "中年女性, 婆媳矛盾, 豪华客厅, 严肃表情"
        }
    ],
    "温情感人": [
        {
            "title": "女儿嫌我丢人，十年后她哭着喊妈",
            "content": """我是[NAME_1]，一个普通的清洁工。十年前，女儿[NAME_2]考上了[PLACE_1]的名牌大学，我高兴得三天三夜没睡着觉。
            
为了供她上学，我每天早上四点就起床，去写字楼扫地。有一次，我去[NAME_2]学校附近打扫卫生，正好碰见她和同学在一起。我高兴地喊她，她却扭头就走，装作不认识我。
            
那天晚上，[NAME_2]给我打电话，声音冷冰冰的："妈，以后你别来学校找我了，我同学都笑话我。"我心里像被刀割一样，但还是说："好，妈听你的。"
            
大学毕业后，[NAME_2]留在了[PLACE_1]工作，找了个有钱的男朋友[NAME_3]。她很少回家，每次打电话都是要钱。我把所有积蓄都给了她，自己还是住在那间小破屋里。
            
去年，[NAME_2]突然回来了，一个人，肚子还挺大。她一进门就哭了："妈，我错了！[NAME_3]是个骗子，他有老婆孩子，我被骗了！"
            
我赶紧扶她坐下："孩子，别哭了，有妈在呢。"[NAME_2]抱着我哭得撕心裂肺："妈，我当年不该嫌弃你，你那么辛苦供我上学，我却那样对你……"
            
我拍着她的背："傻孩子，妈不怪你。人都有糊涂的时候，知错能改就好。"
            
后来，[NAME_2]生了个大胖小子。她辞了[PLACE_1]的工作，回到[PLACE_2]老家，在我身边开了个小店。现在啊，我们祖孙三代住在一起，日子过得踏踏实实。
            
[NAME_2]常说："妈，这辈子最对不起的就是你。"我就笑着说："只要你过得好，妈就知足了。"
            
人啊，别忘了本。父母的恩情，一辈子都还不完。""",
            "keywords": "老年女性清洁工, 母女拥抱, 温馨场景, 感动流泪"
        }
    ],
    "悬疑反转": [
        {
            "title": "老伴去世三年，我在他坟前发现了秘密",
            "content": """我叫[NAME_1]，今年六十五了。老伴[NAME_2]去世三年了，我每个月都去给他上坟。
            
这天，我像往常一样，拎着水果和香烛来到[PLACE_1]的墓地。走到老伴坟前，我愣住了——坟头上摆着一束新鲜的百合花，旁边还有个精致的果篮。
            
我心里咯噔一下。这三年来，除了我和儿子[NAME_3]，从来没人来过。可[NAME_3]昨天刚来过，不可能是他。那会是谁呢？
            
我在墓地守了一下午，快到傍晚的时候，来了个五十多岁的女人。她穿得很体面，手里拿着花，径直走到[NAME_2]的坟前，跪下就哭了起来。
            
我走过去问："你是谁？怎么认识我老伴的？"那女人吓了一跳，抬起头，眼睛红红的："您是[NAME_2]的……"
            
"我是他老婆。"我冷冷地说。
            
女人擦了擦眼泪："我叫[NAME_4]，是[NAME_2]在[PLACE_2]工作时的同事。他……他救过我的命。"
            
原来，三十年前，[NAME_2]在[PLACE_2]的工地上班。有一次，[NAME_4]的儿子掉进了河里，[NAME_2]跳下去把孩子救了上来，自己却受了重伤，腿从此落下了毛病。
            
[NAME_4]说："这些年，我一直想报答他，但他说什么都不肯收。他去世后，我才知道消息，就每个月来看看他。"
            
我听完，眼泪止不住地流。原来老伴当年受伤，不是他说的摔倒，而是救人。他从来没跟我提过这事儿。
            
我拉着[NAME_4]的手说："谢谢你还记得他。他就是这样的人，做了好事从不说。"
            
从那以后，我和[NAME_4]成了朋友。每次去上坟，我们都一起去。人啊，做好事不留名，但好人自有好报，总有人会记得你的好。""",
            "keywords": "墓地, 老年女性, 神秘花束, 悬疑氛围"
        }
    ],
    "邻里纠纷": [
        {
            "title": "楼上天天半夜跳绳，我一招让她闭嘴了",
            "content": """我是[NAME_1]，住在[PLACE_1]的老小区。半年前，楼上搬来个年轻女的[NAME_2]，从此我就没睡过一个好觉。
            
这女的每天晚上十一点开始跳绳，咚咚咚的，震得我家吊灯都晃。我上去敲门，她开门就说："我锻炼身体，碍着你什么事了？"
            
我好声好气地说："大姐，这都晚上十一点了，能不能白天跳？"她翻了个白眼："我白天上班，只能晚上跳。你要是嫌吵，搬走啊！"
            
我气得够呛，但也没办法。找物业，物业说管不了。报警，警察来了说几句，她当面答应，转头继续跳。
            
后来，我儿子[NAME_3]回来了，听说这事儿，笑着说："妈，我有办法。"
            
第二天，[NAME_3]买了个低音炮音响，放在天花板下面。那天晚上，楼上又开始跳了。[NAME_3]立马打开音响，放起了广场舞神曲，声音震天响。
            
不到五分钟，楼上就不跳了。又过了十分钟，[NAME_2]气冲冲地敲我家门："你们干什么呢？吵死了！"
            
[NAME_3]笑眯眯地说："我妈喜欢听歌，碍着你什么事了？你要是嫌吵，搬走啊！"
            
[NAME_2]愣住了，这不就是她说过的话吗？她脸一红，说："那……那我以后不跳了，你们也别放音乐了。"
            
从那以后，楼上安静了。我终于能睡个好觉了。人啊，得讲道理，但碰上不讲理的，你就得用他的方式治他！""",
            "keywords": "居民楼, 中年女性, 愤怒表情, 邻里冲突"
        }
    ],
    "童话故事": [
        {
            "title": "小红帽与大灰狼",
            "content": """从前，有个可爱的小姑娘，大家都叫她小红帽，因为她总是戴着奶奶送的红色帽子。
            
有一天，妈妈对小红帽说："奶奶生病了，你带些点心去看看她吧。记住，路上不要和陌生人说话，也不要离开大路。"
            
小红帽提着篮子出发了。走在森林的小路上，她看到美丽的花朵，听到小鸟的歌声，心情特别好。
            
突然，一只大灰狼出现了。大灰狼装作很友好的样子问："小姑娘，你要去哪里呀？"
            
小红帽忘记了妈妈的叮嘱，天真地说："我要去看奶奶，她住在森林那边的小房子里。"
            
大灰狼眼珠一转，说："森林里有很多漂亮的花，你可以采些送给奶奶。"说完就跑走了。
            
小红帽觉得这主意不错，就去采花了。而大灰狼却抄近路跑到了奶奶家，假装是小红帽敲门。
            
奶奶打开门，大灰狼一口把她吞进了肚子，然后穿上奶奶的衣服，躺在床上等小红帽。
            
小红帽采了一大束花来到奶奶家。她觉得奶奶今天看起来怪怪的："奶奶，你的耳朵怎么这么大呀？""那是为了更好地听你说话呀，亲爱的。"
            
"奶奶，你的眼睛怎么这么大呀？""那是为了更好地看你呀，亲爱的。"
            
"奶奶，你的嘴巴怎么这么大呀？""那是为了更好地吃掉你呀！"大灰狼说完就扑了过来。
            
就在这时，一个猎人路过，听到了屋里的动静。他冲进来，用斧头劈开了大灰狼的肚子，救出了小红帽和奶奶。
            
从此以后，小红帽再也不敢随便和陌生人说话了。她明白了，妈妈的话一定要听，因为外面的世界有危险。""",
            "keywords": "森林, 小女孩, 红帽子, 大灰狼, 童话风格"
        },
        {
            "title": "三只小猪",
            "content": """从前，有三只小猪兄弟，他们长大了，要离开妈妈独立生活。
            
猪妈妈说："孩子们，你们要盖结实的房子，才能抵挡大灰狼。"
            
老大很懒，用稻草盖了一座房子，很快就盖好了。老二也不太勤快，用木头盖了一座房子。只有老三很认真，用砖头一块一块地盖房子，花了很长时间。
            
有一天，大灰狼来了。他先来到老大的稻草房子前，用力一吹，房子就倒了。老大赶紧逃到老二家。
            
大灰狼又来到老二的木头房子前，用力一撞，房子也倒了。两只小猪赶紧逃到老三家。
            
大灰狼来到老三的砖头房子前，又吹又撞，房子纹丝不动。大灰狼气坏了，决定从烟囱爬进去。
            
聪明的老三在壁炉里烧了一大锅开水。大灰狼从烟囱掉下来，正好掉进开水里，烫得嗷嗷叫着逃走了，再也不敢来了。
            
三只小猪高兴地唱起歌来。老大和老二也明白了，做事不能偷懒，要认真才能做好。""",
            "keywords": "农场, 三只小猪, 房子, 大灰狼, 童话风格"
        }
    ],
    "少儿英语": [
        {
            "title": "Hello, My Name is Lily",
            "content": """Hello! 你好！My name is Lily. 我叫莉莉。I am 5 years old. 我五岁了。

Today is a sunny day. 今天是晴天。I go to the park with my mom. 我和妈妈去公园。

In the park, I see a dog. 在公园里，我看到一只狗。The dog is big and brown. 这只狗又大又棕色。I say "Hello, dog!" 我说"你好，狗狗！"

The dog wags its tail. 狗狗摇尾巴。It is very friendly. 它很友好。I pet the dog. 我摸摸狗狗。The dog is happy. 狗狗很开心。

Then I see a cat. 然后我看到一只猫。The cat is small and white. 这只猫又小又白。I say "Hello, cat!" 我说"你好，猫咪！"

The cat says "Meow!" 猫咪说"喵！"I like the cat. 我喜欢猫咪。

Mom says "Time to go home." 妈妈说"该回家了。"I say "Goodbye, dog! Goodbye, cat!" 我说"再见，狗狗！再见，猫咪！"

I had a great day! 我度过了美好的一天！""",
            "keywords": "公园, 小女孩, 动物, 英语学习"
        },
        {
            "title": "Colors and Shapes",
            "content": """Look! 看！This is a red apple. 这是一个红色的苹果。Red, red, red! 红色，红色，红色！

This is a blue ball. 这是一个蓝色的球。Blue, blue, blue! 蓝色，蓝色，蓝色！The ball is round. 球是圆的。

This is a yellow banana. 这是一个黄色的香蕉。Yellow, yellow, yellow! 黄色，黄色，黄色！

This is a green tree. 这是一棵绿色的树。Green, green, green! 绿色，绿色，绿色！The tree is tall. 树很高。

This is an orange. 这是一个橙子。It is orange! 它是橙色的！Orange, orange, orange! 橙色，橙色，橙色！The orange is round. 橙子是圆的。

This is a purple grape. 这是一颗紫色的葡萄。Purple, purple, purple! 紫色，紫色，紫色！The grape is small. 葡萄很小。

I love colors! 我爱颜色！Red, blue, yellow, green, orange, purple! 红色，蓝色，黄色，绿色，橙色，紫色！

Colors make the world beautiful! 颜色让世界变得美丽！""",
            "keywords": "颜色, 形状, 水果, 英语学习"
        }
    ]
}


def generate_story(
    story_type: Optional[str] = None,
    keywords: Optional[str] = None,
    use_llm: Optional[bool] = None,
) -> dict:
    """
    生成短视频爆款故事
    
    Args:
        story_type: 故事类型（逆袭爽文、温情感人、悬疑反转、邻里纠纷）
        keywords: 关键字，用于生成自定义故事（如：婆婆,离婚,逆袭）
        use_llm: 是否尝试使用 LLM 生成（默认 True）
        
    Returns:
        包含 title, content, keywords 的故事字典
    """
    if use_llm is None:
        try:
            from config import load_config
            config = load_config("config/config.yaml")
            use_llm = config.get("story", {}).get("use_llm", True)
        except Exception:
            use_llm = True

    # 尝试使用 LLM 生成
    if use_llm:
        try:
            from services.llm import get_llm_generator
            llm_generator = get_llm_generator()
            llm_story = llm_generator.generate_story(
                story_type or "逆袭爽文", 
                keywords, 
                num_scenes=3
            )
            if llm_story:
                # LLM 生成成功，替换占位符后返回
                llm_story["content"] = replace_placeholders(llm_story["content"])
                llm_story["title"] = replace_placeholders(llm_story["title"])
                return llm_story
        except ImportError as e:
            logger.warning(f"⚠️  LLM 模块不可用，使用预设模板: {e}")
        except Exception as e:
            logger.warning(f"⚠️  LLM 生成失败，使用预设模板: {e}")
    
    # LLM 失败或未启用，使用预设模板
    # 如果提供了关键字，生成自定义故事
    if keywords and keywords.strip():
        story = generate_story_from_keywords(keywords, story_type)
    else:
        # 否则从预设模板中随机选择
        if story_type and story_type in STORY_TEMPLATES:
            stories = STORY_TEMPLATES[story_type]
        else:
            stories = [story for stories_list in STORY_TEMPLATES.values() for story in stories_list]
        
        import copy
        story = copy.deepcopy(random.choice(stories))
    
    # 替换占位符
    story["content"] = replace_placeholders(story["content"])
    story["title"] = replace_placeholders(story["title"])
    
    return story


def generate_story_from_keywords(keywords: str, story_type: Optional[str] = None) -> dict:
    """
    根据关键字生成故事
    
    Args:
        keywords: 关键字，逗号分隔（如：婆婆,离婚,逆袭）
        story_type: 故事类型，用于确定故事风格
        
    Returns:
        生成的故事字典
    """
    keyword_list = [k.strip() for k in keywords.split(',') if k.strip()]
    if not keyword_list:
        raise ValidationError("关键字不能为空")
    
    # 根据故事类型选择模板
    if story_type == "逆袭爽文":
        title, content = generate_comeback_story(keyword_list)
    elif story_type == "温情感人":
        title, content = generate_touching_story(keyword_list)
    elif story_type == "悬疑反转":
        title, content = generate_suspense_story(keyword_list)
    elif story_type == "邻里纠纷":
        title, content = generate_neighbor_story(keyword_list)
    elif story_type == "童话故事":
        title, content = generate_fairy_tale_story(keyword_list)
    elif story_type == "少儿英语":
        title, content = generate_english_story(keyword_list)
    else:
        # 智能判断故事类型
        title, content = smart_generate_story(keyword_list, story_type)
    
    return {
        "title": title,
        "content": content,
        "keywords": ", ".join(keyword_list)
    }


def generate_comeback_story(keywords: list) -> tuple:
    """生成逆袭爽文"""
    main_keyword = keywords[0] if keywords else "主角"
    
    title = f"{main_keyword}看不起我，三年后我让TA高攀不起"
    
    content = f"""我叫[NAME_1]，今年五十多了。三年前，因为{main_keyword}的事，我被赶出了家门。
    
那天，对方指着我说："你凭什么{keywords[1] if len(keywords) > 1 else '在这里'}？赶紧滚！"我当时心都凉了，拎着行李箱就走了。

离开后，我回到老家[PLACE_1]，开始{keywords[2] if len(keywords) > 2 else '创业'}。凭着一股不服输的劲，我没日没夜地干。一年后，生意越做越大。

前些天，当年那个{main_keyword}突然找上门来，态度一百八十度大转变："[NAME_1]啊，我错了！现在遇到困难了，你能不能帮帮忙？"

我看着对方，心里五味杂陈。当年的羞辱我都记得清清楚楚。我淡淡地说："当年你说我不配，现在怎么又来求我了？"

对方哭着说："我当时眼瞎了，不识好人！求你了！"

我沉默了一会儿，说："我可以帮你，但从今往后，我们两清。"说完，我转了钱给对方。

其实啊，这些年我早就看开了。人啊，得靠自己。别人看不起你的时候，你就得争口气，让他们高攀不起！"""
    
    return title, content


def generate_touching_story(keywords: list) -> tuple:
    """生成温情感人故事"""
    main_keyword = keywords[0] if keywords else "亲人"
    
    title = f"{main_keyword}嫌我丢人，多年后TA哭着求原谅"
    
    content = f"""我是[NAME_1]，一个普通人。多年前，{main_keyword}因为{keywords[1] if len(keywords) > 1 else '我的工作'}嫌弃我。

有一次，我去找{main_keyword}，对方却装作不认识我，让我很伤心。后来对方还打电话说："以后别来找我了，丢人。"

我心里像被刀割一样，但还是说："好，我听你的。"从那以后，我很少联系对方，只是默默地{keywords[2] if len(keywords) > 2 else '支持着'}。

去年，{main_keyword}突然回来了，一进门就哭了："我错了！我当年不该那样对你……"

我赶紧说："别哭了，过去的事就过去了。"对方抱着我哭得撕心裂肺。

我拍着对方的背："傻孩子，我不怪你。人都有糊涂的时候，知错能改就好。"

现在啊，我们又在一起了，日子过得踏踏实实。{main_keyword}常说："这辈子最对不起的就是你。"我就笑着说："只要你过得好，我就知足了。"

人啊，别忘了本。亲情是最珍贵的。"""
    
    return title, content


def generate_suspense_story(keywords: list) -> tuple:
    """生成悬疑反转故事"""
    main_keyword = keywords[0] if keywords else "神秘人"
    
    title = f"{main_keyword}的秘密，三年后我终于发现了真相"
    
    content = f"""我叫[NAME_1]，今年六十多了。三年前，{main_keyword}突然{keywords[1] if len(keywords) > 1 else '消失了'}。

这天，我像往常一样去[PLACE_1]，突然发现了一个{keywords[2] if len(keywords) > 2 else '线索'}。我心里咯噔一下，这三年来的疑问终于有了答案。

我仔细调查，发现原来{main_keyword}是为了{keywords[1] if len(keywords) > 1 else '一个秘密'}。当年的事情并不是我想的那样。

后来，我找到了{main_keyword}，对方看到我，眼泪就流下来了："你终于知道真相了……"

原来，三年前{main_keyword}是为了保护我，才{keywords[1] if len(keywords) > 1 else '离开的'}。我听完，眼泪止不住地流。

我说："为什么不早告诉我？"对方说："我怕你担心，只能这样做。"

从那以后，我们和好如初。人啊，有些事情表面看起来是一回事，实际上却是另一回事。不要轻易下结论。"""
    
    return title, content


def generate_neighbor_story(keywords: list) -> tuple:
    """生成邻里纠纷故事"""
    main_keyword = keywords[0] if keywords else "邻居"
    
    title = f"{main_keyword}天天{keywords[1] if len(keywords) > 1 else '吵闹'}，我一招让TA闭嘴了"
    
    content = f"""我是[NAME_1]，住在[PLACE_1]的老小区。半年前，{main_keyword}搬来后，我就没睡过一个好觉。

这{main_keyword}每天{keywords[1] if len(keywords) > 1 else '制造噪音'}，吵得我不得安宁。我上去说，对方却说："我{keywords[2] if len(keywords) > 2 else '有权利这样'}，碍着你什么事了？"

我好声好气地说："能不能注意一下时间？"对方翻了个白眼："你要是嫌吵，搬走啊！"

我气得够呛，但也没办法。找物业，物业说管不了。报警，警察来了说几句，对方当面答应，转头继续。

后来，我儿子[NAME_2]回来了，听说这事儿，笑着说："妈，我有办法。"

第二天，儿子{keywords[2] if len(keywords) > 2 else '用了一个妙招'}。不到五分钟，{main_keyword}就不闹了。又过了十分钟，对方气冲冲地来敲门。

儿子笑眯眯地说："我{keywords[2] if len(keywords) > 2 else '也有权利'}，碍着你什么事了？你要是嫌吵，搬走啊！"

对方愣住了，这不就是TA说过的话吗？脸一红，说："那……那我以后不闹了，你们也别这样了。"

从那以后，楼上安静了。我终于能睡个好觉了。人啊，得讲道理，但碰上不讲理的，你就得用TA的方式治TA！"""
    
    return title, content


def generate_fairy_tale_story(keywords: list) -> tuple:
    """生成童话故事"""
    # 童话关键词映射
    fairy_tale_keywords = {
        "小红帽": ["小红帽", "小姑娘", "红帽子", "女孩"],
        "大灰狼": ["大灰狼", "狼", "野狼"],
        "外婆": ["外婆", "奶奶", "祖母"],
        "森林": ["森林", "树林", "woods"],
        "猎人": ["猎人", "hunter"]
    }
    
    # 检测是否是小红帽故事
    has_girl = any(k in keywords for k in fairy_tale_keywords["小红帽"])
    has_wolf = any(k in keywords for k in fairy_tale_keywords["大灰狼"])
    has_grandma = any(k in keywords for k in fairy_tale_keywords["外婆"])
    
    if has_girl and has_wolf:
        # 生成小红帽故事
        title = "小红帽与大灰狼"
        content = """从前，有个可爱的小姑娘，大家都叫她小红帽，因为她总是戴着奶奶送的红色帽子。

有一天，妈妈对小红帽说："奶奶生病了，你带些点心去看看她吧。记住，路上不要和陌生人说话，也不要离开大路。"

小红帽提着篮子出发了。走在森林的小路上，她看到美丽的花朵，听到小鸟的歌声，心情特别好。

突然，一只大灰狼出现了。大灰狼装作很友好的样子问："小姑娘，你要去哪里呀？"

小红帽忘记了妈妈的叮嘱，天真地说："我要去看奶奶，她住在森林那边的小房子里。"

大灰狼眼珠一转，说："森林里有很多漂亮的花，你可以采些送给奶奶。"说完就跑走了。

小红帽觉得这主意不错，就去采花了。而大灰狼却抄近路跑到了奶奶家，假装是小红帽敲门。

奶奶打开门，大灰狼一口把她吞进了肚子，然后穿上奶奶的衣服，躺在床上等小红帽。

小红帽采了一大束花来到奶奶家。她觉得奶奶今天看起来怪怪的："奶奶，你的耳朵怎么这么大呀？""那是为了更好地听你说话呀，亲爱的。"

"奶奶，你的眼睛怎么这么大呀？""那是为了更好地看你呀，亲爱的。"

"奶奶，你的嘴巴怎么这么大呀？""那是为了更好地吃掉你呀！"大灰狼说完就扑了过来。

就在这时，一个猎人路过，听到了屋里的动静。他冲进来，用斧头劈开了大灰狼的肚子，救出了小红帽和奶奶。

从此以后，小红帽再也不敢随便和陌生人说话了。她明白了，妈妈的话一定要听，因为外面的世界有危险。"""
        return title, content
    
    # 检测是否是三只小猪
    has_pig = any(k in "".join(keywords) for k in ["猪", "小猪"])
    if has_pig and has_wolf:
        title = "三只小猪"
        content = """从前，有三只小猪兄弟，他们长大了，要离开妈妈独立生活。

猪妈妈说："孩子们，你们要盖结实的房子，才能抵挡大灰狼。"

老大很懒，用稻草盖了一座房子，很快就盖好了。老二也不太勤快，用木头盖了一座房子。只有老三很认真，用砖头一块一块地盖房子，花了很长时间。

有一天，大灰狼来了。他先来到老大的稻草房子前，用力一吹，房子就倒了。老大赶紧逃到老二家。

大灰狼又来到老二的木头房子前，用力一撞，房子也倒了。两只小猪赶紧逃到老三家。

大灰狼来到老三的砖头房子前，又吹又撞，房子纹丝不动。大灰狼气坏了，决定从烟囱爬进去。

聪明的老三在壁炉里烧了一大锅开水。大灰狼从烟囱掉下来，正好掉进开水里，烫得嗷嗷叫着逃走了，再也不敢来了。

三只小猪高兴地唱起歌来。老大和老二也明白了，做事不能偷懒，要认真才能做好。"""
        return title, content
    
    # 默认童话故事
    main_keyword = keywords[0] if keywords else "主角"
    title = f"{main_keyword}的奇幻冒险"
    content = f"""从前，有一个{main_keyword}，生活在一个美丽的地方。

有一天，{main_keyword}遇到了{keywords[1] if len(keywords) > 1 else '一个挑战'}。虽然很困难，但{main_keyword}没有放弃。

经过努力和智慧，{main_keyword}终于{keywords[2] if len(keywords) > 2 else '克服了困难'}。

从此以后，{main_keyword}过上了幸福快乐的生活。这个故事告诉我们，勇敢和智慧能帮助我们战胜一切困难。"""
    
    return title, content


def generate_english_story(keywords: list) -> tuple:
    """生成少儿英语故事"""
    main_keyword = keywords[0] if keywords else "Lily"
    
    title = f"Hello, My Name is {main_keyword}"
    
    content = f"""Hello! 你好！My name is {main_keyword}. 我叫{main_keyword}。I am a happy child. 我是一个快乐的孩子。

Today, I learn new words. 今天，我学习新单词。

I see a {keywords[1] if len(keywords) > 1 else 'dog'}. 我看到一只{keywords[1] if len(keywords) > 1 else '狗'}。
The {keywords[1] if len(keywords) > 1 else 'dog'} is cute. {keywords[1] if len(keywords) > 1 else '狗'}很可爱。
I say "Hello!" 我说"你好！"

I like to {keywords[2] if len(keywords) > 2 else 'play'}. 我喜欢{keywords[2] if len(keywords) > 2 else '玩'}。
{keywords[2] if len(keywords) > 2 else 'Playing'} is fun! {keywords[2] if len(keywords) > 2 else '玩'}很有趣！

I learn English every day. 我每天学英语。
English is easy! 英语很简单！
I love English! 我爱英语！

Goodbye! 再见！See you tomorrow! 明天见！"""
    
    return title, content


def smart_generate_story(keywords: list, story_type: Optional[str]) -> tuple:
    """智能判断故事类型并生成"""
    # 童话关键词
    fairy_keywords = ["小红帽", "大灰狼", "小猪", "公主", "王子", "巫婆", "仙女", "魔法", "城堡"]
    
    # 检测是否包含童话关键词
    if any(k in "".join(keywords) for k in fairy_keywords):
        return generate_fairy_tale_story(keywords)
    
    # 默认生成逆袭爽文
    return generate_comeback_story(keywords)


def main():
    story_type = sys.argv[1] if len(sys.argv) > 1 else None
    keywords = sys.argv[2] if len(sys.argv) > 2 else None
    
    if story_type and story_type not in STORY_TEMPLATES and story_type != "--keywords":
        print(f"可用的故事类型: {', '.join(STORY_TEMPLATES.keys())}")
        print("\n使用关键字生成:")
        print("  python3 main.py [故事类型] --keywords 关键字1,关键字2,关键字3")
        print("\n示例:")
        print("  python3 main.py 逆袭爽文 --keywords 婆婆,离婚,创业")
        print("  python3 main.py 邻里纠纷 --keywords 楼上,跳绳,音响")
        return
    
    # 处理关键字参数
    if story_type == "--keywords":
        keywords = sys.argv[2] if len(sys.argv) > 2 else None
        story_type = None
    elif keywords == "--keywords":
        keywords = sys.argv[3] if len(sys.argv) > 3 else None
    
    story = generate_story(story_type, keywords)
    print(json.dumps(story, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
