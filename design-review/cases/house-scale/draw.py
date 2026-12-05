"""Draw idealised SW house elevations on a native sprite grid."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
BG, WHITE, WALL, RECESS, GLASS, PANE, BLACK, RED, DECK = (
    '#0000ff', '#d8d8d8', '#a7a8ad', '#747780', '#424759',
    '#303647', '#202022', '#ba171f', '#542c1c',
)
# Hull lengths are study anchors. These are house elevations, with a short
# deck and bulwark datum to show the scale and connection.
EXAMPLES = [
    (44, 10, 5, 0, 0, 5, 3, 'Compact'),
    (64, 15, 5, 0, 0, 7, 4, 'Coaster'),
    (96, 22, 5, 13, 4, 8, 4, 'Stepped house'),
    (128, 28, 5, 17, 4, 9, 4, 'Liner house'),
]

def run(d, y, start, stop, width, height, gap, colour):
    count = (stop-start+gap)//(width+gap)
    if not count:
        return
    used = count*width+(count-1)*gap
    x = start+(stop-start-used)//2
    for j in range(count):
        a=x+j*(width+gap)
        d.rectangle((a,y,a+width-1,y+height-1),fill=colour)

def house(entry):
    size, length, low, middle, mid_height, bridge, bridge_height, label=entry
    im=Image.new('RGB',(40,22),BG);d=ImageDraw.Draw(im)
    x=5;floor=17; low_top=floor-low;mid_top=low_top-mid_height
    d.rectangle((1,17,length+9,17),fill=DECK)
    d.rectangle((1,18,length+9,19),fill='#7657b6')
    d.line((1,18,length+9,18),fill='#a589dc')
    d.rectangle((x,low_top,x+length-1,floor-1),fill=WALL)
    d.line((x,low_top,x+length-1,low_top),fill=WHITE)
    if middle:
        d.rectangle((x,mid_top,x+middle-1,low_top-1),fill=WALL)
        d.line((x,mid_top,x+middle-1,mid_top),fill=WHITE)
        # Front light and black housing consume two columns before windows.
        d.point((x+1,mid_top+2),fill=RED);d.point((x+2,mid_top+2),fill=BLACK)
        run(d,mid_top+2,x+4,x+middle-1,1,1,1,PANE)
        if size==128:
            d.rectangle((x+bridge,mid_top-2,x+middle-2,mid_top),fill=WALL)
            d.line((x+bridge,mid_top-2,x+middle-2,mid_top-2),fill=WHITE)
            d.line((x+bridge+1,mid_top-2,x+middle-3,mid_top-2),fill='#781625')
        d.line((x+middle+1,low_top,x+length-2,low_top),fill=DECK)
        d.point((x+length-4,low_top),fill='#80685d')
    bridge_top=mid_top-bridge_height
    d.rectangle((x,bridge_top,x+bridge-1,mid_top-1),fill=WHITE)
    d.line((x,bridge_top,x+bridge-1,bridge_top),fill=BLACK)
    run(d,bridge_top+1,x+1,x+bridge-1,1 if size<96 else 2,1 if size==44 else 2,1,GLASS)
    if size<96:
        d.point((x+1,low_top+2),fill=RED);d.point((x+2,low_top+2),fill=BLACK)
        run(d,low_top+2,x+4,x+length-(5 if size==64 else 2),1,1,1,PANE)
        if size==64:
            d.rectangle((x+length-4,low_top+2,x+length-3,floor-1),fill=BLACK)
    elif size==96:
        run(d,low_top+2,x+1,x+length-5,1,1,2,PANE)
        d.rectangle((x+length-4,low_top+2,x+length-4,floor-1),fill=BLACK)
    else:
        a,b=x+4,x+16
        d.rectangle((a,low_top+1,b,floor-2),fill=RECESS)
        d.line((a,floor-1,b,floor-1),fill='#8a766f')
        d.line((a+6,low_top+1,a+6,floor-1),fill=WHITE)
        for j in (a+2,a+8):d.point((j,low_top+2),fill=PANE)
        d.line((b-1,low_top+2,b-1,floor-2),fill=BLACK)
    return im

sheet=Image.new('RGB',(765,330),'#eee');d=ImageDraw.Draw(sheet)
d.text((10,8),'Idealised SW houses | native pixels and 6x detail',fill='black')
descriptions=['Bridge band + cabin openings','Separate door rhythm','Three levels + exposed roof','Service room + sheltered passage']
for j,entry in enumerate(EXAMPLES):
    im=house(entry);im.save(OUT/f'house-{entry[0]}-SW.png')
    x=10+(j%2)*380;y=28+(j//2)*149
    d.text((x,y),f'{entry[0]} px hull | {entry[-1]}',fill='black')
    d.text((x,y+18),descriptions[j],fill='black')
    sheet.paste(im,(x,y+40));sheet.paste(im.resize((240,132),Image.Resampling.NEAREST).crop((0,13,240,131)),(x+108,y+17))
sheet.save(OUT/'ideal-houses-SW.png')
