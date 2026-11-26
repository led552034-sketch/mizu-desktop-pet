import os
from PIL import Image, ImageDraw, ImageFont

font_candidates = [
    '/System/Library/Fonts/PingFang.ttc',
    '/System/Library/Fonts/STHeiti Light.ttc',
]
chosen_font = None
for f in font_candidates:
    if os.path.exists(f):
        chosen_font = f
        break

notes_data = [
    {
        'id': 'note_1',
        'bg': (255, 235, 240), # Soft pastel pink
        'title': '[♥] 鏟屎官～辛苦了！',
        'lines': ['鏟屎官工作辛苦了！', '要記得喝口水、動一動喔～', '米孜一直都在螢幕前陪你！', '最喜歡鏟屎官了！(=^w^=)'],
        'stamp': 'FOR YOU',
    },
    {
        'id': 'note_2',
        'bg': (255, 248, 220), # Warm butter yellow
        'title': '[♥] 鏟屎官摸摸充電站',
        'lines': ['米孜今日電量：99%', '如果鏟屎官覺得有點累的話，', '摸摸米孜就可以補充電力喔！', '呼嚕呼嚕呼嚕～ <3'],
        'stamp': 'CHARGING',
    },
    {
        'id': 'note_3',
        'bg': (230, 245, 235), # Soft mint green
        'title': '[♥] 今日最重要待辦清單',
        'lines': ['1. 鏟屎官要開開心心的', '2. 鏟屎官要記得吃飽飽', '3. 累了就摸摸米孜休息', '4. 米孜永遠最愛鏟屎官！'],
        'stamp': 'LOVE YOU',
    },
    {
        'id': 'note_4',
        'bg': (240, 235, 255), # Soft lavender
        'title': '[♥] 米孜的小秘密',
        'lines': ['偷偷告訴鏟屎官一個秘密：', '只要趴在鏟屎官身邊，', '米孜就會覺得好幸福好溫暖～', '喵嗚～ (つ´ω`)つ'],
        'stamp': 'SWEET',
    },
    {
        'id': 'note_5',
        'bg': (255, 240, 225), # Warm peach
        'title': '[♥] 溫柔守護提醒',
        'lines': ['眨眨眼睛、放鬆肩膀～', '不要太勉強自己喔！', '有任何煩惱或壓力，', '米孜都會幫鏟屎官吃掉！'],
        'stamp': 'GUARDIAN',
    },
    {
        'id': 'note_6',
        'bg': (255, 225, 235), # Rose pink
        'title': '[♥] 給全世界最棒的鏟屎官',
        'lines': ['特此頒發：全世界最棒鏟屎官獎！', '得獎理由：最好的鏟屎官，', '擁有了最愛你的米孜！', '獎品：無限次蹭蹭特權 🐾'],
        'stamp': 'NO.1 MASTER',
    },
    {
        'id': 'note_7',
        'bg': (255, 250, 215), # Cream yellow
        'title': '[♥] 討摸摸小申請',
        'lines': ['鏟屎官～忙完了嗎？', '米孜的下巴空空的，', '好像正好缺一隻鏟屎官的手來搔搔！', '喵嗚～(=^..^=)'],
        'stamp': 'PET ME PLZ',
    },
    {
        'id': 'note_8',
        'bg': (235, 245, 255), # Soft baby blue
        'title': '[♥] 睡前甜甜圈模式',
        'lines': ['米孜先捲成一顆小甜甜圈，', '在螢幕前乖乖守護鏟屎官。', '祝鏟屎官今天也有個好心情～', '呼嚕嚕... zzz...'],
        'stamp': 'SWEET DREAMS',
    },
    {
        'id': 'note_9',
        'bg': (255, 230, 240), # Cherry blossom pink
        'title': '[♥] 鏟屎官專屬小愛心',
        'lines': ['今天送給鏟屎官一顆大愛心！', '不管今天過得怎麼樣，', '你在米孜心裡都是最棒的！', '永遠愛鏟屎官～ (=^w^=)♡'],
        'stamp': 'BEST ONE',
    },
    {
        'id': 'note_10',
        'bg': (245, 245, 225), # Sage cream
        'title': '[♥] 貼心陪伴保證書',
        'lines': ['米孜保證：', '不搗蛋、乖乖陪伴鏟屎官、', '累了送溫暖、無聊時賣萌！', '鏟屎官隨時都可以右鍵摸摸我喔～'],
        'stamp': 'PROMISE',
    },
]

for item in notes_data:
    nw, nh = 290, 225
    im = Image.new('RGBA', (nw, nh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    
    # Soft drop shadow
    draw.rounded_rectangle([6, 6, nw-2, nh-2], radius=10, fill=(0, 0, 0, 30))
    draw.rounded_rectangle([4, 4, nw-4, nh-4], radius=10, fill=(0, 0, 0, 40))
    
    bg = item['bg']
    border_color = (int(bg[0]*0.78), int(bg[1]*0.78), int(bg[2]*0.78), 255)
    draw.rounded_rectangle([0, 0, nw-8, nh-8], radius=10, fill=bg, outline=border_color, width=2)
    
    # Cute pastel washi tape at top center
    tape_w, tape_h = 75, 22
    tape_x = (nw - 8 - tape_w) // 2
    draw.rectangle([tape_x, -4, tape_x + tape_w, tape_h], fill=(255, 255, 240, 190), outline=(220, 215, 200, 200), width=1)
    # Tiny heart on tape
    draw.ellipse([tape_x + tape_w//2 - 4, 5, tape_x + tape_w//2 + 4, 13], fill=(240, 100, 120, 240))
    
    if chosen_font:
        f_title = ImageFont.truetype(chosen_font, 15)
        f_body = ImageFont.truetype(chosen_font, 13)
        f_stamp = ImageFont.truetype(chosen_font, 11)
    else:
        f_title = ImageFont.load_default()
        f_body = ImageFont.load_default()
        f_stamp = ImageFont.load_default()
        
    # Draw title
    draw.text((16, 28), item['title'], fill=(70, 45, 35, 255), font=f_title)
    draw.line([(16, 50), (nw-24, 50)], fill=(int(bg[0]*0.7), int(bg[1]*0.7), int(bg[2]*0.7), 180), width=1)
    
    # Close button visually drawn at top-right
    draw.ellipse([nw - 38, 12, nw - 14, 36], fill=(235, 80, 80, 240), outline=(200, 50, 50, 255), width=2)
    draw.line([(nw - 31, 19), (nw - 21, 29)], fill=(255, 255, 255, 255), width=2)
    draw.line([(nw - 21, 19), (nw - 31, 29)], fill=(255, 255, 255, 255), width=2)
    
    y_text = 62
    for line in item['lines']:
        draw.text((18, y_text), line, fill=(50, 50, 50, 255), font=f_body)
        y_text += 22
        
    # Helpful tip at bottom left
    draw.text((16, nh - 28), "[ 連點兩下或點 x 可收起 ]", fill=(140, 120, 110, 220), font=f_stamp)
        
    stamp_text = item['stamp']
    draw.rectangle([nw - 110, nh - 32, nw - 16, nh - 14], outline=(220, 90, 110, 200), width=1)
    draw.text((nw - 104, nh - 30), stamp_text, fill=(220, 90, 110, 230), font=f_stamp)
    
    im.save(f"assets/notes/{item['id']}.png")

print(f"Generated {len(notes_data)} sweet notes for Master!")

# Generate sweet meme polaroids for Master!
memes = [
    {
        'id': 'meme_love',
        'sprite': 'assets/sprites/sit_look.png',
        'caption': '鏟屎官，米孜最愛你了！',
        'sub': '世界上最棒鏟屎官的專屬桌寵 (=^w^=)',
    },
    {
        'id': 'meme_sleep',
        'sprite': 'assets/sprites/sleep.png',
        'caption': '陪伴鏟屎官安穩的一天～',
        'sub': '米孜是一顆剛出爐的暖暖小麵包 💤',
    },
    {
        'id': 'meme_stretch',
        'sprite': 'assets/sprites/stretch.png',
        'caption': '伸個大懶腰，鏟屎官加油！',
        'sub': '米孜在身邊為鏟屎官打氣應援 ✨',
    },
    {
        'id': 'meme_butt',
        'sprite': 'assets/sprites/butt_view.png',
        'caption': '欣賞米孜的可愛屁屁～',
        'sub': '療癒鏟屎官一整天的疲勞與煩惱 🍑',
    },
]

for m in memes:
    mw, mh = 300, 280
    im = Image.new('RGBA', (mw, mh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([4, 4, mw-4, mh-4], radius=10, fill=(0, 0, 0, 30))
    draw.rounded_rectangle([0, 0, mw-8, mh-8], radius=10, fill=(255, 255, 252, 255), outline=(225, 220, 220, 255), width=2)
    draw.rectangle([18, 18, mw-26, 190], fill=(245, 240, 240, 255), outline=(215, 210, 210, 255), width=1)
    
    sp = Image.open(m['sprite'])
    sp.thumbnail((160, 160), Image.Resampling.LANCZOS)
    px = 18 + (mw - 44 - sp.width) // 2
    py = 18 + (172 - sp.height) // 2
    im.paste(sp, (px, py), sp)
    
    if chosen_font:
        f_cap = ImageFont.truetype(chosen_font, 14)
        f_sub = ImageFont.truetype(chosen_font, 12)
    else:
        f_cap = ImageFont.load_default()
        f_sub = ImageFont.load_default()
        
    # Close button visually drawn at top-right
    draw.ellipse([mw - 36, 12, mw - 12, 36], fill=(235, 80, 80, 240), outline=(200, 50, 50, 255), width=2)
    draw.line([(mw - 29, 19), (mw - 19, 29)], fill=(255, 255, 255, 255), width=2)
    draw.line([(mw - 19, 19), (mw - 29, 29)], fill=(255, 255, 255, 255), width=2)

    draw.text((22, 205), m['caption'], fill=(40, 40, 40, 255), font=f_cap)
    draw.text((22, 230), m['sub'], fill=(120, 100, 100, 255), font=f_sub)
    draw.text((22, 252), "[ 連點兩下或點 x 可收起 ]", fill=(160, 140, 140, 200), font=f_sub)
    
    im.save(f"assets/memes/{m['id']}.png")

print("Generated sweet meme polaroids for Master!")
