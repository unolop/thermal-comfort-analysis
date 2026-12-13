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
