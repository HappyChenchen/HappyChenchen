"""Render two looping pixel animations from the public GitHub contribution calendar."""
import argparse
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from math import sin, cos, tau
from pathlib import Path
from random import Random
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
W, N = 464, 40
PHASES = {
    # sky, horizon, cloud, far ridge, forest, bank, lake, reflected light, sun
    "dawn": "908acb ffcca9 ffe0c3 c587a1 876c95 544e74 788ac1 ffb9ac fff5c9",
    "day": "59b6df fdecc9 fff9e6 83bcca 4f8d9c 285978 439cb7 92e7e2 fffbd8",
    "dusk": "6256a6 ffaf82 ffa8a1 b9698d 774e82 403861 605095 f68b91 fff4b4",
    "night": "141737 545299 575494 393971 292853 181933 292f66 897dca fff6d3",
}


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-date" in a and a.get("data-level") in tuple("01234"):
            self.days[date.fromisoformat(a["data-date"])] = int(a["data-level"])

    def recent(self):
        if not self.days:
            raise ValueError("No contribution calendar found")
        last = max(self.days)
        dates = [last - timedelta(days=i) for i in reversed(range(28))]
        if not all(day in self.days for day in dates):
            raise ValueError("Incomplete contribution calendar")
        print(dates[0], last, "active days", sum(self.days[day] > 0 for day in dates))
        return [self.days[day] for day in dates]


def mix(a, b, k):
    return tuple(round(x + (y-x)*k) for x, y in zip(a, b))


def rgb(code):
    return bytes.fromhex(code)


def canvas(h):
    im = Image.new("RGB", (W, h))
    d = ImageDraw.Draw(im)
    def box(x, y, w, h, color):
        d.rectangle((x, y, x+w-1, y+h-1), color)
    def oval(x, y, rx, ry, color):
        d.ellipse((x-rx, y-ry, x+rx, y+ry), color)
    return im, d, box, oval


def lake(phase, frame):
    im, d, box, oval = canvas(134)
    t = tau * frame / N
    sky, glow, cloud, far, trees, bank, water, shine, sun = map(rgb, PHASES[phase].split())
    far, trees, bank, sun = map(tuple, (far, trees, bank, sun))
    night = phase == "night"
    sx, sy = (233, 28) if phase in ("night", "day") else (233, 53)
    for y in range(79):
        box(0, y, W, 1, mix(sky, glow, min(y/64, 1)))
    rng = Random(45)
    if phase != "day":
        for i in range(85 if night else 36):
            x, y = rng.randrange(W), rng.randrange(4, 44 if night else 26)
            k = (sin(t*2+i) + 1)/2
            c = mix(sky, sun, .35+.65*k)
            box(x, y, 1, 1, c)
            if k > .88 and i % 4 == 0:
                box(x-1, y, 3, 1, c)
                box(x, y-1, 1, 3, c)
    for r, v in [(25, .1), (19, .23), (15, .42), (12, 1)]:
        for y in range(-r, r+1):
            w = round((r*r-y*y)**.5)
            c = mix(mix(sky, glow, min(1,(sy+y)/64)), sun, v)
            box(sx-w, sy+y, 2*w+1, 1, c)
    if night:
        oval(sx+5, sy-4, 10, 10, mix(sky, glow, .38))
    rng = Random(8)
    for i in range(21):
        x, y = rng.randrange(W), rng.randint(7, 57)
        if abs(x-sx)<43 and y<sy+9:
            continue
        x += round(3*sin(t+i))
        c = mix(mix(sky,glow,y/64), cloud, .65)
        for j in range(6):
            box(x+rng.randint(-25,13), y-j, rng.randrange(8,44-j*5), 1, c)
        box(x-28,y+1,55,1,mix(c,glow,.48))
    # Reflections between the two wooded shores.
    for y in range(78,134):
        box(0,y,W,1,mix(shine,water,((y-78)/56)**.6))
    for i in range(490):
        x, y = rng.randrange(W), rng.randrange(78,134)
        dx = round(3*sin(t+i))
        box(x+dx,y,rng.randint(1,14),1, mix(water, shine, rng.random()))
    for i in range(87):
        y = rng.randrange(78,134)
        x = sx+round(rng.gauss(0,5+(y-78)*.32)+sin(t*2+i)*4)
        box(x,y,round(5+4*cos(t*2+i)),1,mix(shine,sun,.65+.34*sin(i+t)))
    for i, c in enumerate([far, trees, bank]):
        for x in range(W):
            height = max(0, abs(x-233)*.19 + 7*sin(x/21+i*2)+4*sin(x/8) + rng.random()*2 + 6-13*i)
            if height < 1:
                continue
            bottom = 77+2*i
            box(x, bottom-int(height), 1, int(height)+1, c)
            if i and x%3 == 0:
                tip = bottom-int(height)-rng.randrange(3,10)
                d.polygon([(x,tip),(x-3,tip+11),(x+3,tip+11)],c)
            if i == 2:
                box(x,bottom+1,1,int(height*.6)+rng.randint(1,5),mix(c,water,.53))
    # A lamplit cottage beneath the pines.
    for x in (335,349,357,409,420,443,453):
        h = rng.randrange(25,50)
        box(x-1,81-h,3,h,bank)
        for k in range(4):
            y = 81-h+k*h//6
            r = 5+k*2
            d.polygon([(x,y),(x-r,y+14+k),(x+r,y+14+k)],bank)
    box(359,78,66,5,bank)
    for i in range(6):
        u = (frame/N+i/6)%1
        x,y = 390+round(14*u+3*sin(u*8)), 52-int(31*u)
        oval(x,y,1+int(u*4),1+int(u*2),mix(mix(sky,glow,y/64),cloud,.8*(1-u)))
    box(387,51,6,17,"#633e50")
    box(386,50,8,3,"#432d49")
    box(367,64,34,16,"#a75254")
    box(367,64,17,16,"#e48b60")
    d.polygon([(363,66),(374,53),(396,53),(406,66)],"#492c49")
    d.polygon([(376,54),(395,54),(403,64),(385,64)],"#aa4053")
    for y in range(56,65,3):
        box(378+y-56,y,18,1,"#d55b50")
    d.polygon([(367,65),(375,56),(383,65)],"#ffba71")
    for x in (369,388,395):
        box(x,69,5,7,"#623344")
        box(x+1,70,3,5,"#fff39a")
    box(377,69,5,11,"#693c48")
    for i in range(17):
        box(rng.randrange(368,401)+round(2*sin(t+i)),rng.randrange(85,101),rng.randrange(2,7),1,mix(shine,sun,.62))
    for x in range(W):
        if x < 117 or x > 391:
            y = 102 + int(.19*min(x,W-x)+3*sin(x/14))
            box(x,y,1,134-y,bank)
            if x%2:
                d.line((x,y,x+rng.randrange(-4,4),y-rng.randint(2,8)),bank)
    # Boardwalk and its reflection.
    for x in (89,156):
        box(x,111,6,23,"#332945")
        box(x+1,111,2,19,"#714354")
    for j in range(6):
        box(58+18*j,110,18,7,"#3f2945")
        box(58+18*j,110,17,4,"#98555a")
        box(58+18*j,110,17,1,"#ffb572")
    for x in (71,162):
        box(x,102,7,16,"#482944")
        box(x+1,103,2,12,"#975560")
        box(x,102,7,2,"#ffc479")
    # Cat watching the sun.
    ink, fur, shade = "#392b4a", "#fff1d4", "#dfa5a2"
    tail = [(134+i,107+round(6*sin(i/9)+3*sin(t)*i/20)) for i in range(21)]
    d.line(tail,ink,width=6)
    d.line(tail,shade,width=4)
    for r,c in [(1,ink),(0,fur)]:
        oval(133,102,8+r,7+r,c)
        oval(134,93,8+r,6+r,c)
        for x in (127,137):
            d.polygon([(x-r,92),(x-r,84-r),(x+5+r,89),(x+5+r,92)],c)
    box(128,87,2,3,shade)
    box(138,87,2,3,shade)
    box(140,93,2,2,ink)
    oval(129,104,3,4,shade)
    box(127,98,14,2,"#de4859")
    box(138,99,2,2,"#ffce67")
    # Blossoms frame the lake.
    bark = "#302342"
    d.line([(16,126),(36,80),(33,56),(49,19)],bark,18)
    for pts in [[(33,70),(64,43),(99,33),(121,9)],[(38,60),(19,43),(0,38)],[(37,49),(78,7)]]:
        d.line(pts,bark,7)
    d.line([(40,80),(38,62),(62,45),(93,35)],"#8a4d63",2)
    petals = ["#592e59","#933f68","#d55877","#ff8c91","#ffd0a3"]
    if night:
        petals = ["#302044","#562c60","#863e79","#ba5987","#ff9da7"]
    for x,y,r in [(5,17,38),(48,9,33),(86,6,28),(114,4,23),(144,0,15),(454,3,29),(420,1,18)]:
        for j in range(82):
            a,b = rng.randint(-r,r),rng.randint(-r,r)
            if a*a+b*b>r*r:
                continue
            k = max(0,min(3,round(1.7-1.9*b/r+rng.uniform(-1,1))))
            oval(x+a,y+b,8,6,petals[k])
            for _ in range(5):
                box(x+a+rng.randrange(-7,7),y+b+rng.randrange(-5,5),3,2,petals[k+1])
    for i in range(23):
        f = (frame/N+i*.379)%1
        x = int(rng.randint(-26,120)+f*89+sin(f*11+i)*10)
        y = int(4+f*130)
        box(x,y,3,1,petals[4])
        box(x+1,y+1,1,1,petals[3])
    return im


def garden(levels, frame):
    im, d, box, oval = canvas(102)
    rng = Random(56)
    t = frame/N*tau
    box(0,0,W,102,"#92c96a")
    for _ in range(680):
        x,y = rng.randrange(W),rng.randrange(102)
        box(x,y,rng.randrange(2,7),2,rng.choice(["#a9d873","#7abb62","#c7df78"]))
    for y in (3,90):
        box(0,y+5,W,5,"#5d9f58")
        box(0,y+1,W,4,"#9a6250")
        box(0,y+1,W,2,"#ffda97")
        for x in range(6,W,17):
            box(x,y-2,5,10,"#734752")
            box(x,y-3,4,9,"#ffc788")
            box(x,y-3,4,3,"#fff1b1")
            box(x+1,y+1,1,1,"#994c46")
    for i in range(72):
        x,y = rng.randrange(W), rng.choice([rng.randrange(11,19),rng.randrange(82,91)])
        if i%3==0:
            oval(x,y,2,2,"#fff2cc" if i%2 else "#ed6682")
            box(x,y,1,1,"#ffb438")
        else:
            d.line((x-2,y-2,x,y,x+2,y-3),"#428455",1)
    for row in (0,1):
        y = 34+32*row
        for x in (16,191):
            for r,c in [(2,"#4c9157"),(0,"#633945"),(-2,"#bb6949"),(-4,"#8c4941")]:
                d.rounded_rectangle((x-r,y-12-r,x+168+r,y+12+r),radius=6,fill=c)
            for i in range(130):
                box(x+rng.randrange(5,163),y+rng.randrange(-7,8),2,1,rng.choice(["#a45b45","#753a3e"]))
    for i,v in enumerate(levels):
        x,y = 28+i%14*24+(7 if i%14>=7 else 0), 36+i//14*32
        oval(x,y+2,8,4,"#6d3441")
        oval(x,y,7,4,"#c4794b")
        oval(x,y,5,3,"#98523f")
        if v==0:
            oval(x,y-1,2,1,"#522f43")
            box(x-1,y-3,2,2,"#f4bc75")
            continue
        dx = round(sin(t+i)*1.5)
        h = 6+v*3
        d.line((x,y,x+dx,y-h),"#2e603e",3)
        for s in (-1,1):
            oval(x+s*4,y-4,4,3,"#335b43")
            oval(x+s*4,y-5,3,2,"#94cb40")
            box(x+s*4,y-6,2,1,"#d3f35a")
        x,y = x+dx,y-h
        r = 1+v
        for a,b in [(0,-1),(-1,0),(1,0),(0,1)]:
            oval(x+a*r,y+b*r,r,r,"#863857")
            oval(x+a*r,y+b*r-1,r-1,r-1,["","#ffe399","#fff5ce","#ff8ca0","#fa557e"][v])
        oval(x,y-1,r//2,r//2,"#ffbd32")
        if v==4:
            for s in (-1,1):
                a,b=x+s*10,y+round(3*sin(t*2)*s)
                box(a-1,b,3,1,"#fffcbd")
                box(a,b-1,1,3,"#fffcbd")
    # Windmill with four canvas sails.
    x,y = 412,39
    oval(x,79,34,6,"#529b58")
    ink = "#573748"
    d.polygon([(x-21,78),(x-13,34),(x+13,34),(x+21,78)],ink)
    d.polygon([(x-18,75),(x-12,37),(x+12,37),(x+18,75)],"#ffda9e")
    d.polygon([(x+7,38),(x+12,37),(x+18,75),(x+9,75)],"#eda06a")
    for j in range(8):
        box(x+rng.randint(-13,10),rng.randint(45,72),4,2,"#d7835c")
    box(x-19,73,39,5,ink)
    oval(x,66,6,6,ink)
    box(x-6,66,13,10,ink)
    box(x-4,66,8,9,"#aa5750")
    box(x+1,69,2,2,"#ffc057")
    d.polygon([(x-21,y),(x,y-20),(x+21,y)],ink)
    d.polygon([(x-16,y-2),(x,y-18),(x+16,y-2)],"#d84b57")
    d.line((x-13,y-4,x,y-16),"#ff9567",2)
    for i in range(4):
        a = (i+.4)*tau/4 + t/4
        def point(r,s):
            return (round(x+r*cos(a)-s*sin(a)),round(y+r*sin(a)+s*cos(a)))
        d.polygon([point(10,0),point(10,6),point(32,8),point(32,0)],"#fff6ca",outline=ink)
        for r in (16,24):
            d.line((point(r,0),point(r,6)),"#e59562",1)
        d.line(((x,y),point(34,0)),ink,2)
    oval(x,y,5,5,ink)
    oval(x,y,3,3,"#ffc555")
    return im


def save(frames, dest):
    frames = [im.resize((W*2, im.height*2),Image.Resampling.NEAREST) for im in frames]
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=120,
                   loop=0, optimize=True, disposal=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--calendar", type=Path, help="Use an offline copy of the contribution calendar")
    parser.add_argument("--phase", choices=PHASES)
    args = parser.parse_args()
    hour = datetime.now(ZoneInfo("Asia/Shanghai")).hour
    phase = args.phase or ("dawn" if 6 <= hour < 9 else "day" if 9 <= hour < 17
                           else "dusk" if 17 <= hour < 20 else "night")
    calendar = Calendar()
    if args.calendar:
        calendar.feed(args.calendar.read_text(encoding="utf-8"))
    else:
        req = Request("https://github.com/users/HappyChenchen/contributions",
                      headers={"User-Agent":"HappyChenchen-profile"})
        with urlopen(req,timeout=25) as response:
            calendar.feed(response.read().decode())
    levels = calendar.recent()
    out = ROOT / "art"
    out.mkdir(exist_ok=True)
    print("Rendering",phase)
    save((lake(phase,i) for i in range(N)),out/"lake.gif")
    save((garden(levels,i) for i in range(N)),out/"garden.gif")


if __name__ == "__main__":
    main()
