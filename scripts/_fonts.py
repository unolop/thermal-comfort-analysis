"""그림 스크립트 공통: 한글 글꼴 등록 (Python 환경마다 matplotlib 글꼴 캐시가 달라 파일을 직접 등록)"""
import os, glob
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

def use_korean_font():
    dirs = ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts'), '/Library/Fonts', '/System/Library/Fonts', 'C:/Windows/Fonts']
    for d in dirs:
        for f in glob.glob(d + '/**/*.tt[cf]', recursive=True) + glob.glob(d + '/**/*.otf', recursive=True):
            if any(k in os.path.basename(f) for k in ('NotoSansCJK', 'NotoSansKR', 'NanumGothic', 'AppleSDGothic', 'malgun')):
                fm.fontManager.addfont(f)
    names = {x.name for x in fm.fontManager.ttflist}
    plt.rcParams['font.family'] = next((n for n in ('Noto Sans CJK KR', 'Noto Sans CJK JP', 'Noto Sans KR', 'NanumGothic',
                                                     'Apple SD Gothic Neo', 'Malgun Gothic') if n in names), 'sans-serif')
    plt.rcParams['axes.unicode_minus'] = False


def to_gif_frame(png_buf):
    """PNG → GIF 프레임. 적응 팔레트가 흰 배경을 회백색으로 합치지 않도록 가장 밝은 색을 순백으로 고정."""
    from PIL import Image
    im = Image.open(png_buf).convert('RGB').quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    pal = im.getpalette()[:255 * 3]
    i = max(range(255), key=lambda k: sum(pal[3 * k:3 * k + 3]))
    if sum(pal[3 * i:3 * i + 3]) >= 3 * 245: pal[3 * i:3 * i + 3] = [255, 255, 255]
    im.putpalette(pal)
    return im
